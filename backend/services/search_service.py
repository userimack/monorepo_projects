from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
from typing import List, Optional, Tuple
from datetime import datetime
import logging

logger = logging.getLogger(__name__)

class SearchService:
    def __init__(self, db: AsyncSession, es_client, qdrant_client):
        self.db = db
        self.es = es_client
        self.qdrant = qdrant_client
    
    async def search(
        self,
        query: str,
        limit: int = 20,
        offset: int = 0,
        categories: Optional[List[str]] = None,
        date_from: Optional[datetime] = None,
        date_to: Optional[datetime] = None
    ) -> Tuple[List[dict], int]:
        sql_query = """
            SELECT id, arxiv_id, title, abstract, published_date, 
                   categories, ingestion_status, created_at
            FROM papers
            WHERE (title ILIKE :query OR abstract ILIKE :query)
        """
        
        params = {"query": f"%{query}%"}
        
        if categories:
            sql_query += " AND categories && :categories"
            params["categories"] = categories
        
        if date_from:
            sql_query += " AND published_date >= :date_from"
            params["date_from"] = date_from
        
        if date_to:
            sql_query += " AND published_date <= :date_to"
            params["date_to"] = date_to
        
        count_query = f"SELECT COUNT(*) FROM ({sql_query}) as subq"
        count_result = await self.db.execute(text(count_query), params)
        total = count_result.scalar()
        
        sql_query += f" ORDER BY published_date DESC LIMIT {limit} OFFSET {offset}"
        
        result = await self.db.execute(text(sql_query), params)
        rows = result.fetchall()
        
        papers = [dict(row._mapping) for row in rows]
        
        return papers, total
    
    async def semantic_search(self, query: str, limit: int = 20) -> List[dict]:
        logger.info(f"Semantic search for: {query}")
        return []
