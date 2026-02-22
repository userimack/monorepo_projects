from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional, List
from pydantic import BaseModel, Field

from api.database import get_db_session, get_qdrant_client
from services.semantic_search import SemanticSearchService
from services.embedding_service import EmbeddingService
from services.vector_store import VectorStore

router = APIRouter()

# Initialize services (will be done at startup)
embedding_service = None
vector_store = None

class SemanticSearchRequest(BaseModel):
    query: str
    limit: int = Field(default=20, le=100)
    offset: int = Field(default=0, ge=0)
    categories: Optional[List[str]] = None
    date_from: Optional[str] = None
    date_to: Optional[str] = None
    min_similarity: float = Field(default=0.7, ge=0.0, le=1.0)

class HybridSearchRequest(BaseModel):
    query: str
    limit: int = Field(default=20, le=100)
    semantic_weight: float = Field(default=0.7, ge=0.0, le=1.0)
    text_weight: float = Field(default=0.3, ge=0.0, le=1.0)
    categories: Optional[List[str]] = None

class SimilarPapersRequest(BaseModel):
    paper_id: str
    limit: int = Field(default=10, le=50)
    min_similarity: float = Field(default=0.7, ge=0.0, le=1.0)

class RecommendationRequest(BaseModel):
    liked_papers: List[str]
    disliked_papers: Optional[List[str]] = None
    limit: int = Field(default=10, le=50)

class ExploreRequest(BaseModel):
    seed_papers: List[str]
    depth: int = Field(default=2, ge=1, le=3)
    breadth: int = Field(default=5, ge=1, le=10)

@router.post("/search")
async def semantic_search(
    request: SemanticSearchRequest,
    db: AsyncSession = Depends(get_db_session)
):
    """
    Perform semantic search using vector embeddings.
    Finds papers based on semantic similarity to the query.
    """
    global embedding_service, vector_store
    
    if not embedding_service:
        embedding_service = EmbeddingService()
        await embedding_service.initialize()
    
    if not vector_store:
        vector_store = VectorStore(get_qdrant_client())
        await vector_store.initialize()
    
    search_service = SemanticSearchService(
        db=db,
        vector_store=vector_store,
        embedding_service=embedding_service
    )
    
    results = await search_service.semantic_search(
        query=request.query,
        limit=request.limit,
        offset=request.offset,
        categories=request.categories,
        date_from=request.date_from,
        date_to=request.date_to,
        min_similarity=request.min_similarity
    )
    
    return results

@router.post("/hybrid-search")
async def hybrid_search(
    request: HybridSearchRequest,
    db: AsyncSession = Depends(get_db_session)
):
    """
    Hybrid search combining semantic and text-based search.
    Provides best of both worlds with weighted combination.
    """
    global embedding_service, vector_store
    
    if not embedding_service:
        embedding_service = EmbeddingService()
        await embedding_service.initialize()
    
    if not vector_store:
        vector_store = VectorStore(get_qdrant_client())
        await vector_store.initialize()
    
    search_service = SemanticSearchService(
        db=db,
        vector_store=vector_store,
        embedding_service=embedding_service
    )
    
    results = await search_service.hybrid_search(
        query=request.query,
        limit=request.limit,
        semantic_weight=request.semantic_weight,
        text_weight=request.text_weight,
        categories=request.categories
    )
    
    return results

@router.post("/similar")
async def find_similar_papers(
    request: SimilarPapersRequest,
    db: AsyncSession = Depends(get_db_session)
):
    """
    Find papers similar to a given paper using vector similarity.
    """
    global embedding_service, vector_store
    
    if not vector_store:
        vector_store = VectorStore(get_qdrant_client())
        await vector_store.initialize()
    
    if not embedding_service:
        embedding_service = EmbeddingService()
        await embedding_service.initialize()
    
    search_service = SemanticSearchService(
        db=db,
        vector_store=vector_store,
        embedding_service=embedding_service
    )
    
    results = await search_service.find_similar_papers(
        paper_id=request.paper_id,
        limit=request.limit,
        min_similarity=request.min_similarity
    )
    
    return {
        "paper_id": request.paper_id,
        "similar_papers": results,
        "count": len(results)
    }

@router.post("/recommend")
async def recommend_papers(
    request: RecommendationRequest,
    db: AsyncSession = Depends(get_db_session)
):
    """
    Get personalized paper recommendations based on user preferences.
    """
    global embedding_service, vector_store
    
    if not vector_store:
        vector_store = VectorStore(get_qdrant_client())
        await vector_store.initialize()
    
    if not embedding_service:
        embedding_service = EmbeddingService()
        await embedding_service.initialize()
    
    search_service = SemanticSearchService(
        db=db,
        vector_store=vector_store,
        embedding_service=embedding_service
    )
    
    results = await search_service.recommend_papers(
        user_liked_papers=request.liked_papers,
        user_disliked_papers=request.disliked_papers,
        limit=request.limit
    )
    
    return {
        "recommendations": results,
        "count": len(results),
        "based_on_liked": len(request.liked_papers),
        "based_on_disliked": len(request.disliked_papers) if request.disliked_papers else 0
    }

@router.post("/explore")
async def explore_research_area(
    request: ExploreRequest,
    db: AsyncSession = Depends(get_db_session)
):
    """
    Explore a research area by traversing similar papers.
    Creates a graph of related papers starting from seed papers.
    """
    global embedding_service, vector_store
    
    if not vector_store:
        vector_store = VectorStore(get_qdrant_client())
        await vector_store.initialize()
    
    if not embedding_service:
        embedding_service = EmbeddingService()
        await embedding_service.initialize()
    
    search_service = SemanticSearchService(
        db=db,
        vector_store=vector_store,
        embedding_service=embedding_service
    )
    
    results = await search_service.explore_research_area(
        seed_papers=request.seed_papers,
        depth=request.depth,
        breadth=request.breadth
    )
    
    return results

@router.get("/concept/{concept}")
async def search_by_concept(
    concept: str,
    limit: int = Query(default=20, le=100),
    db: AsyncSession = Depends(get_db_session)
):
    """
    Search papers by concept using semantic understanding.
    """
    global embedding_service, vector_store
    
    if not embedding_service:
        embedding_service = EmbeddingService()
        await embedding_service.initialize()
    
    if not vector_store:
        vector_store = VectorStore(get_qdrant_client())
        await vector_store.initialize()
    
    search_service = SemanticSearchService(
        db=db,
        vector_store=vector_store,
        embedding_service=embedding_service
    )
    
    results = await search_service.search_by_concept(
        concept=concept,
        limit=limit
    )
    
    return results

@router.get("/clusters")
async def find_paper_clusters(
    min_cluster_size: int = Query(default=5, ge=2),
    sample_size: int = Query(default=1000, le=5000)
):
    """
    Find clusters of similar papers in the vector space.
    """
    global vector_store
    
    if not vector_store:
        vector_store = VectorStore(get_qdrant_client())
        await vector_store.initialize()
    
    results = vector_store.find_paper_clusters(
        min_cluster_size=min_cluster_size,
        sample_size=sample_size
    )
    
    return results
