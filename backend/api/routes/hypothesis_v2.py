from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional, List
from pydantic import BaseModel, Field

from api.database import get_db_session, get_neo4j_driver, get_qdrant_client
from services.gap_detector import GapDetector
from services.hypothesis_generator import HypothesisGenerator
from services.vector_store import VectorStore
from services.embedding_service import EmbeddingService

router = APIRouter()

# Initialize services (will be done at startup)
gap_detector = None
hypothesis_generator = None

class GenerateHypothesesRequest(BaseModel):
    gap_types: Optional[List[str]] = Field(
        default=None,
        description="Types of gaps to analyze: concept, methodological, temporal, citation, vector_space"
    )
    max_per_type: int = Field(default=5, ge=1, le=20)
    min_confidence: float = Field(default=5.0, ge=0.0, le=10.0)

class ConceptGapRequest(BaseModel):
    domain: Optional[str] = None
    min_papers: int = Field(default=5, ge=1)

class MethodologicalGapRequest(BaseModel):
    concept: str
    min_papers: int = Field(default=3, ge=1)

class CrossDomainGapRequest(BaseModel):
    domain1: str
    domain2: str

class StoreHypothesisRequest(BaseModel):
    hypothesis: dict

@router.post("/generate")
async def generate_hypotheses(
    request: GenerateHypothesesRequest,
    db: AsyncSession = Depends(get_db_session)
):
    """
    Generate research hypotheses from detected gaps.
    Analyzes knowledge graph and identifies research opportunities.
    """
    global gap_detector, hypothesis_generator
    
    # Initialize services if needed
    if not gap_detector:
        neo4j_driver = get_neo4j_driver()
        qdrant_client = get_qdrant_client()
        vector_store = VectorStore(qdrant_client)
        gap_detector = GapDetector(db, neo4j_driver, vector_store)
    
    if not hypothesis_generator:
        embedding_service = EmbeddingService()
        qdrant_client = get_qdrant_client()
        vector_store = VectorStore(qdrant_client)
        hypothesis_generator = HypothesisGenerator(
            db, gap_detector, embedding_service, vector_store
        )
    
    # Detect gaps
    gaps = await gap_detector.get_all_gaps(include_types=request.gap_types)
    
    # Generate hypotheses
    hypotheses = await hypothesis_generator.generate_hypotheses_from_gaps(
        gaps=gaps,
        max_per_type=request.max_per_type
    )
    
    # Filter by confidence
    hypotheses = [
        h for h in hypotheses 
        if h['confidence_score'] >= request.min_confidence
    ]
    
    return {
        "hypotheses": hypotheses,
        "count": len(hypotheses),
        "gaps_analyzed": {k: len(v) for k, v in gaps.items()},
        "filters": {
            "gap_types": request.gap_types or "all",
            "min_confidence": request.min_confidence
        }
    }

@router.post("/gaps/concept")
async def find_concept_gaps(
    request: ConceptGapRequest,
    db: AsyncSession = Depends(get_db_session)
):
    """
    Find gaps between frequently co-occurring concepts.
    Identifies concept pairs that appear together but lack direct research.
    """
    global gap_detector
    
    if not gap_detector:
        neo4j_driver = get_neo4j_driver()
        qdrant_client = get_qdrant_client()
        vector_store = VectorStore(qdrant_client)
        gap_detector = GapDetector(db, neo4j_driver, vector_store)
    
    gaps = await gap_detector.find_concept_gaps(
        domain=request.domain,
        min_papers=request.min_papers
    )
    
    return {
        "gaps": gaps,
        "count": len(gaps),
        "domain": request.domain or "all"
    }

@router.post("/gaps/methodological")
async def find_methodological_gaps(
    request: MethodologicalGapRequest,
    db: AsyncSession = Depends(get_db_session)
):
    """
    Find methods that haven't been applied to a specific concept.
    """
    global gap_detector
    
    if not gap_detector:
        neo4j_driver = get_neo4j_driver()
        qdrant_client = get_qdrant_client()
        vector_store = VectorStore(qdrant_client)
        gap_detector = GapDetector(db, neo4j_driver, vector_store)
    
    gaps = await gap_detector.find_methodological_gaps(
        concept=request.concept,
        min_papers=request.min_papers
    )
    
    return {
        "gaps": gaps,
        "count": len(gaps),
        "concept": request.concept
    }

@router.get("/gaps/temporal")
async def find_temporal_gaps(
    lookback_months: int = Query(default=24, ge=6, le=60),
    db: AsyncSession = Depends(get_db_session)
):
    """
    Find concepts that were popular but have declining research.
    Identifies potential revival opportunities.
    """
    global gap_detector
    
    if not gap_detector:
        neo4j_driver = get_neo4j_driver()
        qdrant_client = get_qdrant_client()
        vector_store = VectorStore(qdrant_client)
        gap_detector = GapDetector(db, neo4j_driver, vector_store)
    
    gaps = await gap_detector.find_temporal_gaps(
        lookback_months=lookback_months
    )
    
    return {
        "gaps": gaps,
        "count": len(gaps),
        "lookback_months": lookback_months
    }

@router.post("/gaps/cross-domain")
async def find_cross_domain_gaps(
    request: CrossDomainGapRequest,
    db: AsyncSession = Depends(get_db_session)
):
    """
    Find concepts popular in one domain but unexplored in another.
    """
    global gap_detector
    
    if not gap_detector:
        neo4j_driver = get_neo4j_driver()
        qdrant_client = get_qdrant_client()
        vector_store = VectorStore(qdrant_client)
        gap_detector = GapDetector(db, neo4j_driver, vector_store)
    
    gaps = await gap_detector.find_cross_domain_gaps(
        domain1=request.domain1,
        domain2=request.domain2
    )
    
    return {
        "gaps": gaps,
        "count": len(gaps),
        "domain1": request.domain1,
        "domain2": request.domain2
    }

@router.get("/gaps/citation")
async def find_citation_gaps(
    db: AsyncSession = Depends(get_db_session)
):
    """
    Find highly cited papers that cite each other but lack bridging research.
    """
    global gap_detector
    
    if not gap_detector:
        neo4j_driver = get_neo4j_driver()
        qdrant_client = get_qdrant_client()
        vector_store = VectorStore(qdrant_client)
        gap_detector = GapDetector(db, neo4j_driver, vector_store)
    
    gaps = await gap_detector.find_citation_gaps()
    
    return {
        "gaps": gaps,
        "count": len(gaps)
    }

@router.get("/gaps/vector-space")
async def find_vector_space_gaps(
    sample_size: int = Query(default=500, ge=100, le=2000),
    density_threshold: float = Query(default=0.3, ge=0.1, le=0.5),
    db: AsyncSession = Depends(get_db_session)
):
    """
    Find sparse regions in the embedding space.
    Identifies underexplored areas in the research landscape.
    """
    global gap_detector
    
    if not gap_detector:
        neo4j_driver = get_neo4j_driver()
        qdrant_client = get_qdrant_client()
        vector_store = VectorStore(qdrant_client)
        gap_detector = GapDetector(db, neo4j_driver, vector_store)
    
    gaps = await gap_detector.find_vector_space_gaps(
        sample_size=sample_size,
        density_threshold=density_threshold
    )
    
    return {
        "gaps": gaps,
        "count": len(gaps),
        "sample_size": sample_size
    }

@router.get("/gaps/all")
async def get_all_gaps(
    include_types: Optional[str] = Query(
        default=None,
        description="Comma-separated list of gap types"
    ),
    db: AsyncSession = Depends(get_db_session)
):
    """
    Get all types of research gaps in one request.
    """
    global gap_detector
    
    if not gap_detector:
        neo4j_driver = get_neo4j_driver()
        qdrant_client = get_qdrant_client()
        vector_store = VectorStore(qdrant_client)
        gap_detector = GapDetector(db, neo4j_driver, vector_store)
    
    types_list = None
    if include_types:
        types_list = [t.strip() for t in include_types.split(',')]
    
    gaps = await gap_detector.get_all_gaps(include_types=types_list)
    
    return {
        "gaps": gaps,
        "summary": {k: len(v) for k, v in gaps.items()},
        "total_gaps": sum(len(v) for v in gaps.values())
    }

@router.post("/store")
async def store_hypothesis(
    request: StoreHypothesisRequest,
    db: AsyncSession = Depends(get_db_session)
):
    """
    Store a generated hypothesis in the database.
    """
    global hypothesis_generator
    
    if not hypothesis_generator:
        embedding_service = EmbeddingService()
        qdrant_client = get_qdrant_client()
        vector_store = VectorStore(qdrant_client)
        neo4j_driver = get_neo4j_driver()
        gap_detector_instance = GapDetector(db, neo4j_driver, vector_store)
        hypothesis_generator = HypothesisGenerator(
            db, gap_detector_instance, embedding_service, vector_store
        )
    
    hypothesis_id = await hypothesis_generator.store_hypothesis(request.hypothesis)
    
    return {
        "hypothesis_id": hypothesis_id,
        "status": "stored",
        "message": "Hypothesis successfully stored"
    }

@router.get("/list")
async def list_hypotheses(
    limit: int = Query(default=20, le=100),
    offset: int = Query(default=0, ge=0),
    min_confidence: float = Query(default=0.0, ge=0.0, le=10.0),
    hypothesis_type: Optional[str] = None,
    db: AsyncSession = Depends(get_db_session)
):
    """
    List stored hypotheses with filtering.
    """
    query = """
        SELECT id, hypothesis_text, hypothesis_type, concepts_involved,
               novelty_score, feasibility_score, confidence_score,
               status, created_at
        FROM hypotheses
        WHERE confidence_score >= :min_confidence
    """
    
    params = {"min_confidence": min_confidence, "limit": limit, "offset": offset}
    
    if hypothesis_type:
        query += " AND hypothesis_type = :hypothesis_type"
        params["hypothesis_type"] = hypothesis_type
    
    query += " ORDER BY confidence_score DESC, created_at DESC LIMIT :limit OFFSET :offset"
    
    result = await db.execute(text(query), params)
    hypotheses = [dict(row._mapping) for row in result.fetchall()]
    
    return {
        "hypotheses": hypotheses,
        "count": len(hypotheses),
        "filters": {
            "min_confidence": min_confidence,
            "hypothesis_type": hypothesis_type
        }
    }
