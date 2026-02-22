from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional
from datetime import datetime
from pydantic import BaseModel, Field

from api.database import get_db_session
from services.temporal_analysis import TemporalAnalysisService

router = APIRouter()

class ConceptEvolutionRequest(BaseModel):
    concept: str
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    interval: str = Field(default="month", pattern="^(day|week|month|year)$")

class ConceptCoEvolutionRequest(BaseModel):
    concept1: str
    concept2: str
    months: int = Field(default=24, ge=1, le=60)

class TrendPredictionRequest(BaseModel):
    concept: str
    historical_months: int = Field(default=12, ge=3, le=36)
    forecast_months: int = Field(default=6, ge=1, le=12)

@router.post("/concept-evolution")
async def get_concept_evolution(
    request: ConceptEvolutionRequest,
    db: AsyncSession = Depends(get_db_session)
):
    """
    Track how a concept evolves over time.
    Shows frequency of concept mentions across time periods.
    """
    service = TemporalAnalysisService(db)
    
    start_date = datetime.fromisoformat(request.start_date) if request.start_date else None
    end_date = datetime.fromisoformat(request.end_date) if request.end_date else None
    
    results = await service.get_concept_evolution(
        concept=request.concept,
        start_date=start_date,
        end_date=end_date,
        interval=request.interval
    )
    
    return results

@router.get("/emerging-topics")
async def identify_emerging_topics(
    lookback_months: int = Query(default=6, ge=1, le=24),
    comparison_months: int = Query(default=12, ge=6, le=48),
    min_papers: int = Query(default=5, ge=1),
    growth_threshold: float = Query(default=2.0, ge=1.0),
    db: AsyncSession = Depends(get_db_session)
):
    """
    Identify emerging research topics based on growth rate.
    Compares recent activity to historical baseline.
    """
    service = TemporalAnalysisService(db)
    
    results = await service.identify_emerging_topics(
        lookback_months=lookback_months,
        comparison_months=comparison_months,
        min_papers=min_papers,
        growth_threshold=growth_threshold
    )
    
    return {
        "emerging_topics": results,
        "count": len(results),
        "parameters": {
            "lookback_months": lookback_months,
            "comparison_months": comparison_months,
            "min_papers": min_papers,
            "growth_threshold": growth_threshold
        }
    }

@router.get("/citation-trends/{paper_id}")
async def analyze_citation_trends(
    paper_id: str,
    months: int = Query(default=12, ge=1, le=60),
    db: AsyncSession = Depends(get_db_session)
):
    """
    Analyze citation trends for a specific paper over time.
    """
    service = TemporalAnalysisService(db)
    
    results = await service.analyze_citation_trends(
        paper_id=paper_id,
        months=months
    )
    
    return results

@router.get("/research-velocity")
async def get_research_velocity(
    category: Optional[str] = Query(default=None),
    months: int = Query(default=24, ge=6, le=60),
    db: AsyncSession = Depends(get_db_session)
):
    """
    Measure research velocity (publication rate) over time.
    Shows how fast research is progressing in a field.
    """
    service = TemporalAnalysisService(db)
    
    results = await service.get_research_velocity(
        category=category,
        months=months
    )
    
    return results

@router.post("/concept-co-evolution")
async def find_concept_co_evolution(
    request: ConceptCoEvolutionRequest,
    db: AsyncSession = Depends(get_db_session)
):
    """
    Analyze how two concepts co-evolve over time.
    Shows correlation and co-occurrence patterns.
    """
    service = TemporalAnalysisService(db)
    
    results = await service.find_concept_co_evolution(
        concept1=request.concept1,
        concept2=request.concept2,
        months=request.months
    )
    
    return results

@router.post("/predict-trends")
async def predict_future_trends(
    request: TrendPredictionRequest,
    db: AsyncSession = Depends(get_db_session)
):
    """
    Predict future trends for a concept using historical data.
    Uses linear regression for simple forecasting.
    """
    service = TemporalAnalysisService(db)
    
    results = await service.predict_future_trends(
        concept=request.concept,
        historical_months=request.historical_months,
        forecast_months=request.forecast_months
    )
    
    return results
