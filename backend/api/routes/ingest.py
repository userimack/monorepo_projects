from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from uuid import uuid4

from api.database import get_db_session
from models.schemas import IngestRequest, IngestResponse
from services.ingest_service import IngestService

router = APIRouter()

@router.post("/arxiv", response_model=IngestResponse)
async def ingest_arxiv(
    request: IngestRequest,
    db: AsyncSession = Depends(get_db_session)
):
    service = IngestService(db)
    
    job_id = uuid4()
    papers_queued = await service.queue_arxiv_papers(
        job_id=job_id,
        source_ids=request.source_ids,
        categories=request.categories,
        date_from=request.date_from,
        date_to=request.date_to,
        max_results=request.max_results
    )
    
    return IngestResponse(
        job_id=job_id,
        status="queued",
        message=f"Queued {papers_queued} papers for ingestion",
        papers_queued=papers_queued
    )

@router.get("/status/{job_id}")
async def get_ingest_status(
    job_id: str,
    db: AsyncSession = Depends(get_db_session)
):
    service = IngestService(db)
    status = await service.get_job_status(job_id)
    if not status:
        raise HTTPException(status_code=404, detail="Job not found")
    return status

@router.get("/queue")
async def get_queue_status(
    db: AsyncSession = Depends(get_db_session)
):
    service = IngestService(db)
    queue_stats = await service.get_queue_stats()
    return queue_stats
