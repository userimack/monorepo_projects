from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
from typing import List, Optional
from uuid import UUID
from datetime import datetime
import logging
import json

from services.arxiv_fetcher import ArxivFetcher

logger = logging.getLogger(__name__)

class IngestService:
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def queue_arxiv_papers(
        self,
        job_id: UUID,
        source_ids: Optional[List[str]] = None,
        categories: Optional[List[str]] = None,
        date_from: Optional[str] = None,
        date_to: Optional[str] = None,
        max_results: int = 100
    ) -> int:
        async with ArxivFetcher() as fetcher:
            if source_ids:
                papers = await fetcher.fetch_by_ids(source_ids)
            else:
                papers = await fetcher.fetch_papers(
                    categories=categories,
                    date_from=date_from,
                    date_to=date_to,
                    max_results=max_results
                )
        
        queued_count = 0
        for paper in papers:
            await self._queue_paper(job_id, paper)
            queued_count += 1
        
        logger.info(f"Queued {queued_count} papers for job {job_id}")
        return queued_count
    
    async def _queue_paper(self, job_id: UUID, paper: dict):
        query = """
            INSERT INTO ingestion_queue (source, source_id, metadata, priority)
            VALUES (:source, :source_id, :metadata, :priority)
            ON CONFLICT DO NOTHING
        """
        
        await self.db.execute(text(query), {
            "source": "arxiv",
            "source_id": paper['arxiv_id'],
            "metadata": json.dumps(paper),
            "priority": 5
        })
        await self.db.commit()
    
    async def get_job_status(self, job_id: str) -> Optional[dict]:
        query = """
            SELECT status, COUNT(*) as count
            FROM ingestion_queue
            WHERE metadata->>'job_id' = :job_id
            GROUP BY status
        """
        
        result = await self.db.execute(text(query), {"job_id": job_id})
        rows = result.fetchall()
        
        if not rows:
            return None
        
        status_counts = {row[0]: row[1] for row in rows}
        return {
            "job_id": job_id,
            "status_counts": status_counts
        }
    
    async def get_queue_stats(self) -> dict:
        query = """
            SELECT status, COUNT(*) as count
            FROM ingestion_queue
            GROUP BY status
        """
        
        result = await self.db.execute(text(query))
        rows = result.fetchall()
        
        stats = {row[0]: row[1] for row in rows}
        
        return {
            "queue_stats": stats,
            "total": sum(stats.values())
        }
