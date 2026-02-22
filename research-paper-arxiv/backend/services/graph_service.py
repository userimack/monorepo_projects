from typing import List, Optional, Dict, Any
import logging

logger = logging.getLogger(__name__)

class GraphService:
    def __init__(self, neo4j_driver):
        self.driver = neo4j_driver
    
    async def execute_query(self, cypher: str, parameters: Optional[Dict[str, Any]] = None) -> List[dict]:
        async with self.driver.session() as session:
            result = await session.run(cypher, parameters or {})
            records = await result.data()
            return records
    
    async def explore_neighborhood(
        self,
        node_id: str,
        node_type: str = "Paper",
        depth: int = 2,
        relationship_types: Optional[List[str]] = None
    ) -> dict:
        rel_filter = ""
        if relationship_types:
            rel_types = "|".join(relationship_types)
            rel_filter = f":{rel_types}"
        
        cypher = f"""
            MATCH path = (n:{node_type} {{id: $node_id}})-[{rel_filter}*1..{depth}]-(connected)
            RETURN path
            LIMIT 100
        """
        
        async with self.driver.session() as session:
            result = await session.run(cypher, {"node_id": node_id})
            records = await result.data()
            
            nodes = []
            edges = []
            node_ids = set()
            
            for record in records:
                path = record.get('path')
                if path:
                    for node in path.nodes:
                        node_id = node.get('id')
                        if node_id not in node_ids:
                            nodes.append({
                                "id": node_id,
                                "type": list(node.labels)[0] if node.labels else "Unknown",
                                "properties": dict(node)
                            })
                            node_ids.add(node_id)
                    
                    for rel in path.relationships:
                        edges.append({
                            "source": rel.start_node.get('id'),
                            "target": rel.end_node.get('id'),
                            "type": rel.type,
                            "properties": dict(rel)
                        })
            
            return {
                "nodes": nodes,
                "edges": edges,
                "count": len(nodes)
            }
