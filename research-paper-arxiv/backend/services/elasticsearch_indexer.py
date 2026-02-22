from elasticsearch import AsyncElasticsearch
from typing import Dict, List, Optional
import logging

logger = logging.getLogger(__name__)

class ElasticsearchIndexer:
    def __init__(self, es_client: AsyncElasticsearch):
        self.es = es_client
        self.index_name = "research_papers"
    
    async def initialize(self):
        await self._create_index()
    
    async def _create_index(self):
        index_settings = {
            "settings": {
                "number_of_shards": 1,
                "number_of_replicas": 0,
                "analysis": {
                    "analyzer": {
                        "scientific_analyzer": {
                            "type": "custom",
                            "tokenizer": "standard",
                            "filter": ["lowercase", "stop", "snowball"]
                        }
                    }
                }
            },
            "mappings": {
                "properties": {
                    "paper_id": {"type": "keyword"},
                    "arxiv_id": {"type": "keyword"},
                    "title": {
                        "type": "text",
                        "analyzer": "scientific_analyzer",
                        "fields": {
                            "keyword": {"type": "keyword"}
                        }
                    },
                    "abstract": {
                        "type": "text",
                        "analyzer": "scientific_analyzer"
                    },
                    "full_text": {
                        "type": "text",
                        "analyzer": "scientific_analyzer"
                    },
                    "authors": {
                        "type": "text",
                        "fields": {
                            "keyword": {"type": "keyword"}
                        }
                    },
                    "categories": {"type": "keyword"},
                    "primary_category": {"type": "keyword"},
                    "published_date": {"type": "date"},
                    "concepts": {"type": "keyword"},
                    "methods": {"type": "keyword"},
                    "datasets": {"type": "keyword"},
                    "sections": {
                        "type": "object",
                        "properties": {
                            "introduction": {"type": "text"},
                            "methodology": {"type": "text"},
                            "results": {"type": "text"},
                            "conclusion": {"type": "text"}
                        }
                    }
                }
            }
        }
        
        try:
            exists = await self.es.indices.exists(index=self.index_name)
            if not exists:
                await self.es.indices.create(index=self.index_name, body=index_settings)
                logger.info(f"Created index: {self.index_name}")
            else:
                logger.info(f"Index already exists: {self.index_name}")
        except Exception as e:
            logger.error(f"Error creating index: {e}")
    
    async def index_paper(self, paper_data: Dict, parsed_content: Dict = None, entities: Dict = None):
        doc = {
            "paper_id": str(paper_data.get('id')),
            "arxiv_id": paper_data.get('arxiv_id'),
            "title": paper_data.get('title'),
            "abstract": paper_data.get('abstract', ''),
            "authors": paper_data.get('authors', []),
            "categories": paper_data.get('categories', []),
            "primary_category": paper_data.get('primary_category'),
            "published_date": paper_data.get('published_date')
        }
        
        if parsed_content:
            doc['full_text'] = parsed_content.get('full_text', '')
            doc['sections'] = parsed_content.get('sections', {})
        
        if entities:
            doc['concepts'] = [e['text'] for e in entities.get('concepts', [])]
            doc['methods'] = [e['text'] for e in entities.get('methods', [])]
            doc['datasets'] = [e['text'] for e in entities.get('datasets', [])]
        
        try:
            await self.es.index(
                index=self.index_name,
                id=doc['paper_id'],
                body=doc
            )
            logger.info(f"Indexed paper: {doc['arxiv_id']}")
        except Exception as e:
            logger.error(f"Error indexing paper {doc.get('arxiv_id')}: {e}")
    
    async def search_papers(
        self,
        query: str,
        categories: Optional[List[str]] = None,
        date_from: Optional[str] = None,
        date_to: Optional[str] = None,
        size: int = 20,
        from_: int = 0
    ) -> Dict:
        must_clauses = [
            {
                "multi_match": {
                    "query": query,
                    "fields": ["title^3", "abstract^2", "full_text"],
                    "type": "best_fields"
                }
            }
        ]
        
        filter_clauses = []
        
        if categories:
            filter_clauses.append({
                "terms": {"categories": categories}
            })
        
        if date_from or date_to:
            date_range = {}
            if date_from:
                date_range["gte"] = date_from
            if date_to:
                date_range["lte"] = date_to
            
            filter_clauses.append({
                "range": {"published_date": date_range}
            })
        
        search_body = {
            "query": {
                "bool": {
                    "must": must_clauses,
                    "filter": filter_clauses
                }
            },
            "size": size,
            "from": from_,
            "highlight": {
                "fields": {
                    "title": {},
                    "abstract": {},
                    "full_text": {"fragment_size": 150}
                }
            }
        }
        
        try:
            response = await self.es.search(index=self.index_name, body=search_body)
            
            hits = response['hits']['hits']
            total = response['hits']['total']['value']
            
            results = []
            for hit in hits:
                result = hit['_source']
                result['score'] = hit['_score']
                if 'highlight' in hit:
                    result['highlights'] = hit['highlight']
                results.append(result)
            
            return {
                "results": results,
                "total": total,
                "took": response['took']
            }
        except Exception as e:
            logger.error(f"Error searching papers: {e}")
            return {"results": [], "total": 0, "took": 0}
    
    async def delete_paper(self, paper_id: str):
        try:
            await self.es.delete(index=self.index_name, id=paper_id)
            logger.info(f"Deleted paper from index: {paper_id}")
        except Exception as e:
            logger.error(f"Error deleting paper {paper_id}: {e}")
    
    async def bulk_index_papers(self, papers: List[Dict]):
        bulk_data = []
        
        for paper in papers:
            bulk_data.append({
                "index": {
                    "_index": self.index_name,
                    "_id": str(paper.get('id'))
                }
            })
            bulk_data.append(paper)
        
        if bulk_data:
            try:
                await self.es.bulk(body=bulk_data)
                logger.info(f"Bulk indexed {len(papers)} papers")
            except Exception as e:
                logger.error(f"Error bulk indexing papers: {e}")
