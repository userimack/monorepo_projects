from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
import time

from api.database import get_db_session, get_es_client, get_qdrant_client
from models.schemas import SearchRequest, SearchResponse
from services.search_service import SearchService

router = APIRouter()

@router.post("/", response_model=SearchResponse)
async def search_papers(
    request: SearchRequest,
    db: AsyncSession = Depends(get_db_session)
):
    start_time = time.time()
    
    service = SearchService(db, get_es_client(), get_qdrant_client())
    papers, total = await service.search(
        query=request.query,
        limit=request.limit,
        offset=request.offset,
        categories=request.categories,
        date_from=request.date_from,
        date_to=request.date_to
    )
    
    took_ms = (time.time() - start_time) * 1000
    
    return SearchResponse(
        papers=papers,
        total=total,
        query=request.query,
        took_ms=took_ms
    )

@router.get("/semantic")
async def semantic_search(
    query: str,
    limit: int = 20,
    db: AsyncSession = Depends(get_db_session)
):
    service = SearchService(db, get_es_client(), get_qdrant_client())
    results = await service.semantic_search(query, limit)
    return {"query": query, "results": results}
