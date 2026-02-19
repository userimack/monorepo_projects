from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List, Optional
from uuid import UUID

from api.database import get_db_session
from models.schemas import HypothesisResponse, HypothesisGenerateRequest
from services.hypothesis_service import HypothesisService

router = APIRouter()

@router.post("/generate")
async def generate_hypotheses(
    request: HypothesisGenerateRequest,
    db: AsyncSession = Depends(get_db_session)
):
    service = HypothesisService(db)
    
    hypotheses = await service.generate_hypotheses(
        strategy=request.strategy,
        source_domain=request.source_domain,
        target_domain=request.target_domain,
        limit=request.limit,
        min_score=request.min_score
    )
    
    return {
        "hypotheses": hypotheses,
        "count": len(hypotheses),
        "strategy": request.strategy
    }

@router.get("/", response_model=List[HypothesisResponse])
async def list_hypotheses(
    limit: int = Query(default=20, le=100),
    offset: int = Query(default=0, ge=0),
    type: Optional[str] = None,
    min_score: float = Query(default=0.0, ge=0.0, le=1.0),
    db: AsyncSession = Depends(get_db_session)
):
    service = HypothesisService(db)
    hypotheses = await service.list_hypotheses(
        limit=limit,
        offset=offset,
        hypothesis_type=type,
        min_score=min_score
    )
    return hypotheses

@router.get("/{hypothesis_id}", response_model=HypothesisResponse)
async def get_hypothesis(
    hypothesis_id: UUID,
    db: AsyncSession = Depends(get_db_session)
):
    service = HypothesisService(db)
    hypothesis = await service.get_hypothesis_by_id(hypothesis_id)
    if not hypothesis:
        raise HTTPException(status_code=404, detail="Hypothesis not found")
    return hypothesis
