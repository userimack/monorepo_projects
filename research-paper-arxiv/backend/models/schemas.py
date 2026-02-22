from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime
from uuid import UUID

class PaperBase(BaseModel):
    arxiv_id: str
    title: str
    abstract: Optional[str] = None
    doi: Optional[str] = None
    published_date: Optional[datetime] = None
    categories: List[str] = []
    primary_category: Optional[str] = None

class PaperCreate(PaperBase):
    pdf_url: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None

class PaperResponse(PaperBase):
    id: UUID
    ingestion_status: str
    created_at: datetime
    
    class Config:
        from_attributes = True

class PaperDetail(PaperResponse):
    pdf_stored_path: Optional[str] = None
    authors: List[Dict[str, Any]] = []
    citations: List[Dict[str, Any]] = []
    entities: List[Dict[str, Any]] = []

class AuthorBase(BaseModel):
    name: str
    normalized_name: Optional[str] = None

class AuthorCreate(AuthorBase):
    semantic_scholar_id: Optional[str] = None
    orcid: Optional[str] = None

class AuthorResponse(AuthorBase):
    id: UUID
    h_index: Optional[int] = None
    citation_count: Optional[int] = None
    
    class Config:
        from_attributes = True

class SearchRequest(BaseModel):
    query: str
    limit: int = Field(default=20, le=100)
    offset: int = Field(default=0, ge=0)
    categories: Optional[List[str]] = None
    date_from: Optional[datetime] = None
    date_to: Optional[datetime] = None

class SearchResponse(BaseModel):
    papers: List[PaperResponse]
    total: int
    query: str
    took_ms: float

class IngestRequest(BaseModel):
    source: str = Field(default="arxiv")
    source_ids: Optional[List[str]] = None
    categories: Optional[List[str]] = None
    date_from: Optional[str] = None
    date_to: Optional[str] = None
    max_results: int = Field(default=100, le=1000)

class IngestResponse(BaseModel):
    job_id: UUID
    status: str
    message: str
    papers_queued: int

class HypothesisBase(BaseModel):
    type: str
    title: str
    statement: str
    rationale: Optional[str] = None

class HypothesisCreate(HypothesisBase):
    evidence: Optional[Dict[str, Any]] = None
    suggested_experiment: Optional[str] = None
    required_expertise: List[str] = []
    estimated_timeline: Optional[str] = None
    estimated_cost: Optional[str] = None

class HypothesisResponse(HypothesisBase):
    id: UUID
    novelty_score: Optional[float] = None
    testability_score: Optional[float] = None
    feasibility_score: Optional[float] = None
    overall_score: Optional[float] = None
    generated_at: datetime
    
    class Config:
        from_attributes = True

class HypothesisGenerateRequest(BaseModel):
    strategy: str = Field(description="method_transfer, combination_gap, contradiction_resolution, or extension_gap")
    source_domain: Optional[str] = None
    target_domain: Optional[str] = None
    limit: int = Field(default=10, le=50)
    min_score: float = Field(default=0.5, ge=0.0, le=1.0)

class GraphQueryRequest(BaseModel):
    cypher: str
    parameters: Optional[Dict[str, Any]] = None

class GraphExploreRequest(BaseModel):
    node_id: str
    node_type: str = Field(default="Paper")
    depth: int = Field(default=2, le=3)
    relationship_types: Optional[List[str]] = None
