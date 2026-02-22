from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from typing import List, Optional
from uuid import UUID

from api.database import get_db_session
from models.schemas import PaperResponse, PaperDetail
from services.paper_service import PaperService

router = APIRouter()

@router.get("/", response_model=List[PaperResponse])
async def list_papers(
    limit: int = Query(default=20, le=100),
    offset: int = Query(default=0, ge=0),
    category: Optional[str] = None,
    db: AsyncSession = Depends(get_db_session)
):
    service = PaperService(db)
    papers = await service.list_papers(limit=limit, offset=offset, category=category)
    return papers

@router.get("/{paper_id}", response_model=PaperDetail)
async def get_paper(
    paper_id: UUID,
    db: AsyncSession = Depends(get_db_session)
):
    service = PaperService(db)
    paper = await service.get_paper_by_id(paper_id)
    if not paper:
        raise HTTPException(status_code=404, detail="Paper not found")
    return paper

@router.get("/{paper_id}/citations")
async def get_paper_citations(
    paper_id: UUID,
    db: AsyncSession = Depends(get_db_session)
):
    service = PaperService(db)
    citations = await service.get_citations(paper_id)
    return {"paper_id": paper_id, "citations": citations}

@router.get("/{paper_id}/graph")
async def get_paper_graph(
    paper_id: UUID,
    depth: int = Query(default=2, le=3),
    db: AsyncSession = Depends(get_db_session)
):
    service = PaperService(db)
    graph_data = await service.get_paper_graph(paper_id, depth)
    return graph_data
