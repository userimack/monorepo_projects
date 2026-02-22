from typing import Dict, List, Optional
import logging
from datetime import datetime

logger = logging.getLogger(__name__)

class GraphPopulator:
    def __init__(self, neo4j_driver):
        self.driver = neo4j_driver
    
    async def populate_paper(self, paper_id: str, paper_data: dict, entities: dict):
        async with self.driver.session() as session:
            await self._create_paper_node(session, paper_id, paper_data)
            
            if paper_data.get('authors'):
                await self._create_author_nodes(session, paper_id, paper_data['authors'])
            
            await self._create_concept_nodes(session, paper_id, entities.get('concepts', []))
            await self._create_method_nodes(session, paper_id, entities.get('methods', []))
            await self._create_dataset_nodes(session, paper_id, entities.get('datasets', []))
            
            logger.info(f"Populated graph for paper {paper_id}")
    
    async def _create_paper_node(self, session, paper_id: str, paper_data: dict):
        query = """
        MERGE (p:Paper {id: $paper_id})
        SET p.arxiv_id = $arxiv_id,
            p.title = $title,
            p.abstract = $abstract,
            p.published_date = datetime($published_date),
            p.categories = $categories,
            p.primary_category = $primary_category,
            p.updated_at = datetime()
        RETURN p
        """
        
        await session.run(query, {
            "paper_id": paper_id,
            "arxiv_id": paper_data.get('arxiv_id'),
            "title": paper_data.get('title'),
            "abstract": paper_data.get('abstract', '')[:1000],
            "published_date": paper_data.get('published_date') or datetime.now().isoformat(),
            "categories": paper_data.get('categories', []),
            "primary_category": paper_data.get('primary_category')
        })
    
    async def _create_author_nodes(self, session, paper_id: str, authors: List[str]):
        for idx, author_name in enumerate(authors):
            query = """
            MERGE (a:Author {normalized_name: $normalized_name})
            SET a.name = $name
            WITH a
            MATCH (p:Paper {id: $paper_id})
            MERGE (a)-[r:AUTHORED]->(p)
            SET r.position = $position
            """
            
            await session.run(query, {
                "normalized_name": author_name.lower().strip(),
                "name": author_name,
                "paper_id": paper_id,
                "position": idx
            })
    
    async def _create_concept_nodes(self, session, paper_id: str, concepts: List[Dict]):
        for concept in concepts[:50]:
            query = """
            MERGE (c:Concept {normalized: $normalized})
            SET c.name = $name,
                c.type = $type
            WITH c
            MATCH (p:Paper {id: $paper_id})
            MERGE (p)-[r:USES_CONCEPT]->(c)
            SET r.confidence = $confidence
            """
            
            await session.run(query, {
                "normalized": concept['normalized'],
                "name": concept['text'],
                "type": concept.get('type', 'concept'),
                "paper_id": paper_id,
                "confidence": concept.get('confidence', 0.7)
            })
    
    async def _create_method_nodes(self, session, paper_id: str, methods: List[Dict]):
        for method in methods[:30]:
            query = """
            MERGE (m:Method {normalized: $normalized})
            SET m.name = $name
            WITH m
            MATCH (p:Paper {id: $paper_id})
            MERGE (p)-[r:USES_METHOD]->(m)
            SET r.confidence = $confidence
            """
            
            await session.run(query, {
                "normalized": method['normalized'],
                "name": method['text'],
                "paper_id": paper_id,
                "confidence": method.get('confidence', 0.75)
            })
    
    async def _create_dataset_nodes(self, session, paper_id: str, datasets: List[Dict]):
        for dataset in datasets[:20]:
            query = """
            MERGE (d:Dataset {normalized: $normalized})
            SET d.name = $name
            WITH d
            MATCH (p:Paper {id: $paper_id})
            MERGE (p)-[r:USES_DATASET]->(d)
            SET r.confidence = $confidence
            """
            
            await session.run(query, {
                "normalized": dataset['normalized'],
                "name": dataset['text'],
                "paper_id": paper_id,
                "confidence": dataset.get('confidence', 0.8)
            })
    
    async def create_citation_relationship(self, citing_paper_id: str, cited_paper_id: str, context: str = None):
        async with self.driver.session() as session:
            query = """
            MATCH (citing:Paper {id: $citing_id})
            MATCH (cited:Paper {id: $cited_id})
            MERGE (citing)-[r:CITES]->(cited)
            SET r.context = $context,
                r.created_at = datetime()
            """
            
            await session.run(query, {
                "citing_id": citing_paper_id,
                "cited_id": cited_paper_id,
                "context": context
            })
    
    async def get_paper_neighborhood(self, paper_id: str, depth: int = 2) -> Dict:
        async with self.driver.session() as session:
            query = """
            MATCH path = (p:Paper {id: $paper_id})-[*1..$depth]-(connected)
            RETURN path
            LIMIT 100
            """
            
            result = await session.run(query, {"paper_id": paper_id, "depth": depth})
            records = await result.data()
            
            nodes = []
            edges = []
            node_ids = set()
            
            for record in records:
                path = record.get('path')
                if path:
                    for node in path.nodes:
                        node_id = node.get('id') or node.get('normalized')
                        if node_id and node_id not in node_ids:
                            nodes.append({
                                "id": node_id,
                                "type": list(node.labels)[0] if node.labels else "Unknown",
                                "properties": dict(node)
                            })
                            node_ids.add(node_id)
                    
                    for rel in path.relationships:
                        edges.append({
                            "source": rel.start_node.get('id') or rel.start_node.get('normalized'),
                            "target": rel.end_node.get('id') or rel.end_node.get('normalized'),
                            "type": rel.type,
                            "properties": dict(rel)
                        })
            
            return {
                "nodes": nodes,
                "edges": edges,
                "count": len(nodes)
            }
