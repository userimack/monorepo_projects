from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, text
from typing import List, Optional
from uuid import UUID
import logging

logger = logging.getLogger(__name__)

class PaperService:
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def list_papers(
        self, 
        limit: int = 20, 
        offset: int = 0, 
        category: Optional[str] = None
    ) -> List[dict]:
        query = """
            SELECT id, arxiv_id, title, abstract, published_date, 
                   categories, ingestion_status, created_at
            FROM papers
            WHERE ingestion_status = 'completed'
        """
        
        if category:
            query += f" AND '{category}' = ANY(categories)"
        
        query += f" ORDER BY published_date DESC LIMIT {limit} OFFSET {offset}"
        
        result = await self.db.execute(text(query))
        rows = result.fetchall()
        
        return [dict(row._mapping) for row in rows]
    
    async def get_paper_by_id(self, paper_id: UUID) -> Optional[dict]:
        query = """
            SELECT p.*, 
                   array_agg(DISTINCT jsonb_build_object(
                       'id', a.id, 
                       'name', a.name,
                       'position', pa.author_position
                   )) FILTER (WHERE a.id IS NOT NULL) as authors
            FROM papers p
            LEFT JOIN paper_authors pa ON p.id = pa.paper_id
            LEFT JOIN authors a ON pa.author_id = a.id
            WHERE p.id = :paper_id
            GROUP BY p.id
        """
        
        result = await self.db.execute(text(query), {"paper_id": str(paper_id)})
        row = result.fetchone()
        
        if row:
            return dict(row._mapping)
        return None
    
    async def get_citations(self, paper_id: UUID) -> List[dict]:
        query = """
            SELECT p.id, p.arxiv_id, p.title, c.citation_context
            FROM citations c
            JOIN papers p ON c.cited_paper_id = p.id
            WHERE c.citing_paper_id = :paper_id
        """
        
        result = await self.db.execute(text(query), {"paper_id": str(paper_id)})
        rows = result.fetchall()
        
        return [dict(row._mapping) for row in rows]
    
    async def get_paper_graph(self, paper_id: UUID, depth: int = 2) -> dict:
        return {
            "nodes": [],
            "edges": [],
            "message": "Graph visualization coming in Phase 1 completion"
        }
