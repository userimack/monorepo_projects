# Research Nexus: Phased Implementation Roadmap

## Overview

This roadmap breaks down Research Nexus implementation into 4 phases, designed for a solo developer or 2-person team working 10-20 hours/week. Total timeline: 20-24 weeks.

---

## Phase 1: Foundation (6 weeks)

### Goal
Working paper ingestion pipeline + basic knowledge graph + simple search API

### Deliverables
1. arXiv bulk ingestion (500K papers)
2. PostgreSQL database with papers, authors, citations
3. Neo4j graph with Paper, Author, Concept nodes
4. Basic entity extraction (authors, concepts, methods)
5. REST API with search endpoint
6. Docker Compose development environment

### Demo
"Search for 'graph neural networks', see 100 papers with authors and basic metadata. Click paper to see citation connections."

### Technical Tasks

#### Week 1-2: Infrastructure Setup
**Tasks:**
- [ ] Set up project structure (backend/, frontend/, docker/)
- [ ] Create Docker Compose with PostgreSQL, Neo4j, Elasticsearch
- [ ] Initialize FastAPI project with basic routing
- [ ] Set up PostgreSQL schema (papers, authors, citations tables)
- [ ] Configure Neo4j with APOC plugin
- [ ] Set up pytest framework with fixtures
- [ ] Initialize Git repository with .gitignore

**Subtasks:**
```bash
# Project structure
mkdir -p backend/{api,services,models,tests}
mkdir -p frontend/{src,public}
mkdir -p docker

# Database migrations
pip install alembic
alembic init migrations
# Create initial migration for papers, authors tables

# Testing setup
pip install pytest pytest-asyncio pytest-cov
# Create conftest.py with database fixtures
```

**Definition of Done:**
- [ ] `docker-compose up` starts all services
- [ ] FastAPI responds at http://localhost:8000/health
- [ ] PostgreSQL accepts connections
- [ ] Neo4j browser accessible at http://localhost:7474
- [ ] Tests run with `pytest` (even if only smoke tests)

#### Week 3-4: arXiv Ingestion Pipeline
**Tasks:**
- [ ] Implement ArxivFetcher service (API client)
- [ ] Create ingestion queue in PostgreSQL
- [ ] Build PDF downloader with MinIO integration
- [ ] Implement PDFParser using PyMuPDF
- [ ] Create deduplication service (ID + title matching)
- [ ] Build retry logic with exponential backoff
- [ ] Add ingestion monitoring (logs, metrics)

**Subtasks:**
```python
# Core services to implement
backend/services/fetcher.py      # ArxivFetcher class
backend/services/parser.py       # PDFParser class
backend/services/queue.py        # IngestionQueue class
backend/services/storage.py      # MinIOStorage class
backend/services/dedup.py        # DeduplicationService class

# API endpoints
POST /api/v1/ingest/arxiv        # Trigger arXiv ingestion
GET  /api/v1/ingest/status       # Check ingestion progress
```

**Definition of Done:**
- [ ] Can fetch 1000 papers from arXiv API
- [ ] Papers stored in PostgreSQL with metadata
- [ ] PDFs downloaded to MinIO
- [ ] Duplicate detection prevents re-ingestion
- [ ] Failed jobs move to retry queue
- [ ] Integration test: ingest 100 papers end-to-end

#### Week 5: Entity Extraction
**Tasks:**
- [ ] Install spaCy + SciBERT models
- [ ] Implement EntityExtractor service
- [ ] Extract authors from paper metadata
- [ ] Extract concepts using noun phrase chunking
- [ ] Extract methods using regex patterns
- [ ] Store entities in PostgreSQL extracted_entities table
- [ ] Create author normalization logic

**Subtasks:**
```python
# Entity extraction pipeline
backend/services/extractor.py   # EntityExtractor class
backend/models/entities.py      # Entity data models

# Processing pipeline
1. Parse PDF → extract sections
2. Run NER on abstract + introduction
3. Extract noun phrases as concepts
4. Pattern match for methods/datasets
5. Store in extracted_entities table
```

**Definition of Done:**
- [ ] Extract 5+ entity types per paper
- [ ] Author names normalized (lowercase, stripped)
- [ ] Concepts extracted with confidence scores
- [ ] Unit tests for extraction accuracy (>70%)
- [ ] Process 100 papers in <5 minutes

#### Week 6: Graph Construction + Search API
**Tasks:**
- [ ] Implement Neo4jService for graph operations
- [ ] Create Paper, Author, Concept nodes from PostgreSQL
- [ ] Build AUTHORED, CITES, USES_CONCEPT edges
- [ ] Index Elasticsearch with paper full-text
- [ ] Implement search endpoint (keyword + filters)
- [ ] Create paper detail endpoint with graph neighborhood
- [ ] Write integration tests for graph queries

**Subtasks:**
```python
# Neo4j integration
backend/services/neo4j_service.py
  - create_paper_node()
  - create_author_node()
  - create_citation_edge()
  - get_paper_neighborhood()

# API endpoints
GET /api/v1/papers?q=query&category=cs.AI&limit=20
GET /api/v1/papers/{id}
GET /api/v1/papers/{id}/citations
GET /api/v1/papers/{id}/graph?depth=2
```

**Definition of Done:**
- [ ] 500K papers in Neo4j with relationships
- [ ] Search returns relevant results in <200ms
- [ ] Graph queries (2-hop) complete in <100ms
- [ ] API documented with OpenAPI/Swagger
- [ ] End-to-end test: search → view paper → explore graph

### Dependencies
- None (greenfield project)

### Risk Register

| Risk | Probability | Impact | Mitigation |
|------|-------------|--------|------------|
| arXiv API rate limiting | Medium | High | Implement exponential backoff, cache responses |
| PDF parsing failures | High | Medium | Fallback to text extraction, log failures for review |
| Neo4j memory issues | Low | High | Monitor heap usage, set query timeouts |
| Slow ingestion speed | Medium | Medium | Profile bottlenecks, parallelize with Celery |
| Entity extraction low accuracy | Medium | Medium | Fine-tune patterns, add manual review queue |

### Team Requirements
- **Backend Developer**: 12 person-weeks
  - Python, FastAPI, PostgreSQL, Neo4j
  - Experience with async programming
- **DevOps (optional)**: 2 person-weeks
  - Docker, database administration

**Total Effort:** 12-14 person-weeks

---

## Phase 2: Intelligence Layer (5 weeks)

### Goal
Semantic search + concept normalization + temporal graph properties

### Deliverables
1. Qdrant vector database with paper embeddings
2. Semantic search API endpoint
3. Concept normalization pipeline with alias resolution
4. Concept hierarchy (parent-child relationships)
5. Temporal metrics (citation velocity, concept emergence)
6. Enhanced search combining keyword + semantic + graph

### Demo
"Ask 'What are recent advances in protein folding?', get semantically relevant papers ranked by recency and impact. See concept map showing 'AlphaFold' → 'deep learning' → 'structural biology' hierarchy."

### Technical Tasks

#### Week 7-8: Vector Embeddings + Semantic Search
**Tasks:**
- [ ] Set up Qdrant vector database
- [ ] Install sentence-transformers (SPECTER2 model)
- [ ] Generate embeddings for all papers (title + abstract)
- [ ] Create EmbeddingService for batch processing
- [ ] Build semantic search endpoint
- [ ] Implement hybrid search (keyword + semantic)
- [ ] Add result re-ranking by relevance

**Subtasks:**
```python
# Embedding service
backend/services/embedding.py
  - embed_paper(paper: Dict) -> str
  - embed_query(query: str) -> List[float]
  - semantic_search(query: str, limit: int, filters: Dict)
  - hybrid_search(query: str, alpha: float)  # Combine keyword + semantic

# Batch embedding job
python scripts/generate_embeddings.py --batch-size 1000
# Process 500K papers @ 100 papers/sec = ~90 minutes

# API endpoint
GET /api/v1/search/semantic?q=query&limit=20&filters={"category": "cs.AI"}
```

**Definition of Done:**
- [ ] All papers have embeddings in Qdrant
- [ ] Semantic search returns relevant results
- [ ] Hybrid search outperforms keyword-only (manual evaluation)
- [ ] Search latency <300ms (including re-ranking)
- [ ] Unit tests for embedding generation

#### Week 9: Concept Normalization
**Tasks:**
- [ ] Implement ConceptNormalizer service
- [ ] Build fuzzy matching for concept aliases
- [ ] Create concept merging logic (combine duplicates)
- [ ] Add manual review queue for ambiguous concepts
- [ ] Update Neo4j with normalized concept nodes
- [ ] Create concept search endpoint

**Subtasks:**
```python
# Concept normalization
backend/services/concept_normalizer.py
  - normalize(concept_text: str) -> str
  - find_similar(concept: str, threshold: float) -> List[str]
  - merge_concepts(concept_ids: List[str]) -> str
  - add_alias(concept_id: str, alias: str)

# Normalization pipeline
1. Extract raw concepts from papers
2. Lowercase + strip whitespace
3. Fuzzy match against existing (fuzz.ratio > 85)
4. If match found, add as alias
5. If no match, create new concept
6. Periodic job to merge similar concepts

# API endpoint
GET /api/v1/concepts?q=query
GET /api/v1/concepts/{id}
POST /api/v1/concepts/merge  # Admin endpoint
```

**Definition of Done:**
- [ ] Concept duplication reduced by >50%
- [ ] Common aliases mapped correctly (e.g., "GAN" → "Generative Adversarial Network")
- [ ] Normalization runs in <1 second per concept
- [ ] Manual review queue for ambiguous cases
- [ ] Integration test: extract + normalize 1000 concepts

#### Week 10: Concept Hierarchy
**Tasks:**
- [ ] Analyze concept co-occurrence patterns
- [ ] Build parent-child relationships using co-occurrence
- [ ] Create SUBCONCEPT_OF edges in Neo4j
- [ ] Implement concept hierarchy visualization data
- [ ] Add concept browsing API endpoints
- [ ] Create concept timeline (first appearance, growth)

**Subtasks:**
```python
# Hierarchy building
backend/services/hierarchy_builder.py
  - build_hierarchy(concepts: List[str]) -> Dict
  - calculate_cooccurrence(c1: str, c2: str) -> int
  - infer_parent_child(c1: str, c2: str) -> bool

# Cypher queries
// Find concepts frequently used together
MATCH (p:Paper)-[:USES_CONCEPT]->(c1:Concept)
MATCH (p)-[:USES_CONCEPT]->(c2:Concept)
WHERE c1 <> c2
RETURN c1.name, c2.name, count(p) as cooccurrence
ORDER BY cooccurrence DESC

// Create hierarchy edges
MATCH (child:Concept {name: "Graph Neural Network"})
MATCH (parent:Concept {name: "Neural Network"})
CREATE (child)-[:SUBCONCEPT_OF {confidence: 0.9}]->(parent)

# API endpoints
GET /api/v1/concepts/{id}/hierarchy
GET /api/v1/concepts/{id}/timeline
```

**Definition of Done:**
- [ ] Top 1000 concepts have parent relationships
- [ ] Hierarchy depth ≤ 5 levels
- [ ] Concept timeline shows emergence dates
- [ ] Visualization data format documented
- [ ] Unit tests for hierarchy inference

#### Week 11: Temporal Graph Properties
**Tasks:**
- [ ] Calculate citation velocity for all papers
- [ ] Detect emerging concepts (growth rate)
- [ ] Track author productivity over time
- [ ] Add temporal filters to search API
- [ ] Create trending concepts endpoint
- [ ] Build citation network evolution queries

**Subtasks:**
```python
# Temporal metrics
backend/services/temporal_metrics.py
  - calculate_citation_velocity(paper_id: str) -> float
  - detect_emerging_concepts(threshold: float) -> List[Dict]
  - author_productivity_timeline(author_id: str) -> Dict

# Cypher queries for temporal analysis
// Citation velocity
MATCH (p:Paper)-[c:CITES]->(cited:Paper)
WHERE cited.published_date > datetime() - duration({years: 2})
WITH cited, count(c) as citations,
     duration.between(cited.published_date, datetime()).months as months
SET cited.citation_velocity = toFloat(citations) / months

// Emerging concepts
MATCH (c:Concept)<-[r:USES_CONCEPT]-(p:Paper)
WHERE c.first_seen > datetime() - duration({years: 1})
WITH c, collect(p.published_date) as dates
WITH c, [d IN dates WHERE d > datetime() - duration({months: 6})] as recent
WHERE size(recent) > size(dates) * 0.6
RETURN c.name, size(recent) as growth_rate

# API endpoints
GET /api/v1/trending/concepts?period=6months
GET /api/v1/trending/papers?metric=citation_velocity
GET /api/v1/authors/{id}/timeline
```

**Definition of Done:**
- [ ] Citation velocity calculated for all papers
- [ ] Trending concepts endpoint returns top 50
- [ ] Temporal filters work in search API
- [ ] Performance: metrics update in <5 minutes for full graph
- [ ] Integration test: query trending concepts from last year

### Dependencies
- Phase 1 complete (graph + search infrastructure)

### Risk Register

| Risk | Probability | Impact | Mitigation |
|------|-------------|--------|------------|
| Embedding generation too slow | Medium | Medium | Use GPU, batch processing, cache embeddings |
| Concept normalization errors | High | Medium | Manual review queue, confidence thresholds |
| Hierarchy inference inaccurate | Medium | Low | Use multiple signals (co-occurrence, embeddings, citations) |
| Qdrant memory overflow | Low | High | Monitor memory, implement pagination |
| Temporal queries timeout | Medium | Medium | Add indexes, materialize computed properties |

### Team Requirements
- **Backend Developer**: 10 person-weeks
  - ML/NLP experience (embeddings, transformers)
  - Graph algorithms knowledge
- **Data Scientist (optional)**: 2 person-weeks
  - Validate concept hierarchy quality
  - Tune semantic search parameters

**Total Effort:** 10-12 person-weeks

---

## Phase 3: Hypothesis Engine (5 weeks)

### Goal
Generate novel research hypotheses using graph analysis + LLM

### Deliverables
1. Method Transfer detector
2. Combination Gap detector
3. Contradiction Resolution detector
4. Extension Gap detector
5. LLM integration for hypothesis articulation
6. Hypothesis validation pipeline (novelty, testability, feasibility scores)
7. Hypothesis storage + API endpoints

### Demo
"Given domain 'drug discovery', generate 10 hypotheses. Top result: 'Applying graph attention networks (successful in molecular property prediction) to protein-ligand binding affinity prediction.' Novelty: 0.92, Testability: 0.88, Feasibility: 0.75."

### Technical Tasks

#### Week 12-13: Gap Detection Algorithms
**Tasks:**
- [ ] Implement MethodTransferDetector
- [ ] Implement CombinationGapDetector
- [ ] Implement ContradictionDetector
- [ ] Implement ExtensionGapDetector
- [ ] Write Cypher queries for each strategy
- [ ] Create hypothesis data model in PostgreSQL
- [ ] Build batch processing pipeline

**Subtasks:**
```python
# Detector implementations
backend/services/hypothesis/method_transfer.py
  - find_transfer_opportunities(source: str, target: str) -> List[Dict]

backend/services/hypothesis/combination_gap.py
  - find_combination_gaps(min_cooccurrence: int) -> List[Dict]

backend/services/hypothesis/contradiction.py
  - find_contradictions() -> List[Dict]
  - detect_contradiction_in_abstracts(abs1: str, abs2: str) -> bool

backend/services/hypothesis/extension_gap.py
  - find_extension_gaps(min_citations: int) -> List[Dict]

# PostgreSQL schema
CREATE TABLE hypotheses (
    id UUID PRIMARY KEY,
    type VARCHAR(50),
    title TEXT,
    statement TEXT,
    rationale TEXT,
    evidence JSONB,
    suggested_experiment TEXT,
    required_expertise TEXT[],
    estimated_timeline VARCHAR(50),
    estimated_cost VARCHAR(20),
    novelty_score FLOAT,
    testability_score FLOAT,
    feasibility_score FLOAT,
    overall_score FLOAT,
    generated_at TIMESTAMP,
    source_papers TEXT[]
);
```

**Definition of Done:**
- [ ] Each detector returns ≥10 candidate gaps
- [ ] Cypher queries execute in <5 seconds
- [ ] Hypothesis data model supports all strategies
- [ ] Unit tests for each detector
- [ ] Integration test: run all detectors on sample domain

#### Week 14: LLM Integration
**Tasks:**
- [ ] Set up Anthropic/OpenAI API client
- [ ] Design prompt templates for each hypothesis type
- [ ] Implement LLMService with retry logic
- [ ] Create hypothesis articulation pipeline
- [ ] Add structured output parsing (JSON)
- [ ] Implement confidence calibration
- [ ] Add cost tracking for API usage

**Subtasks:**
```python
# LLM service
backend/services/llm_service.py
  - generate(prompt: str, temperature: float) -> str
  - articulate_hypothesis(gap: Dict, strategy: str) -> Dict
  - parse_structured_output(response: str) -> Dict
  - estimate_cost(tokens: int) -> float

# Prompt templates
backend/prompts/method_transfer.txt
backend/prompts/combination_gap.txt
backend/prompts/contradiction.txt
backend/prompts/extension_gap.txt

# Example prompt structure
"""
You are a research scientist analyzing research gaps.

Context: {context}
Evidence: {evidence}

Generate a research hypothesis in JSON format:
{
  "title": "...",
  "statement": "...",
  "rationale": "...",
  ...
}
"""

# API configuration
ANTHROPIC_API_KEY=sk-...
MODEL=claude-3-5-sonnet-20241022
MAX_TOKENS=1000
TEMPERATURE=0.3
```

**Definition of Done:**
- [ ] LLM generates well-formed hypotheses
- [ ] JSON parsing success rate >95%
- [ ] Average cost per hypothesis <$0.01
- [ ] Retry logic handles rate limits
- [ ] Unit tests with mocked LLM responses

#### Week 15: Validation Pipeline
**Tasks:**
- [ ] Implement novelty scoring (literature coverage)
- [ ] Implement testability scoring (experiment feasibility)
- [ ] Implement feasibility scoring (resource requirements)
- [ ] Create hypothesis ranking algorithm
- [ ] Add filtering by score thresholds
- [ ] Build hypothesis comparison logic
- [ ] Create hypothesis export functionality

**Subtasks:**
```python
# Validation service
backend/services/hypothesis/validator.py
  - calculate_novelty(hypothesis: Dict) -> float
  - calculate_testability(hypothesis: Dict) -> float
  - calculate_feasibility(hypothesis: Dict) -> float
  - rank_hypotheses(hypotheses: List[Dict]) -> List[Dict]

# Novelty calculation
def calculate_novelty(hypothesis: Dict) -> float:
    # Check if concepts/methods already combined
    with neo4j.session() as session:
        result = session.run("""
            MATCH (p:Paper)-[:USES_METHOD]->(m:Method {name: $method})
            MATCH (p)-[:USES_CONCEPT]->(c:Concept {name: $concept})
            RETURN count(p) as existing_work
        """, method=hypothesis['method'], concept=hypothesis['concept'])
        
        existing = result.single()['existing_work']
        return max(0.0, 1.0 - (existing / 10.0))

# Ranking formula
overall_score = 0.4 * novelty + 0.3 * testability + 0.3 * feasibility
```

**Definition of Done:**
- [ ] All hypotheses have scores (0-1 range)
- [ ] Ranking produces sensible ordering (manual review)
- [ ] Filtering by score works correctly
- [ ] Export to JSON/CSV formats
- [ ] Unit tests for scoring functions

#### Week 16: Hypothesis API + Storage
**Tasks:**
- [ ] Create hypothesis generation endpoint
- [ ] Build hypothesis listing endpoint with filters
- [ ] Implement hypothesis detail endpoint
- [ ] Add hypothesis voting/feedback system
- [ ] Create hypothesis bookmarking
- [ ] Build hypothesis comparison view
- [ ] Write API documentation

**Subtasks:**
```python
# API endpoints
POST /api/v1/hypotheses/generate
  Body: {
    "strategy": "method_transfer",
    "source_domain": "computer vision",
    "target_domain": "drug discovery",
    "limit": 10
  }
  Response: {
    "hypotheses": [...],
    "count": 10,
    "generation_time_ms": 2340
  }

GET /api/v1/hypotheses?type=method_transfer&min_score=0.7&limit=20
GET /api/v1/hypotheses/{id}
POST /api/v1/hypotheses/{id}/vote  # Body: {"vote": "up"|"down"}
POST /api/v1/hypotheses/{id}/bookmark
GET /api/v1/hypotheses/compare?ids=uuid1,uuid2

# Caching strategy
- Cache generated hypotheses for 24 hours
- Invalidate cache when new papers added
- Use Redis for hypothesis generation queue
```

**Definition of Done:**
- [ ] Generate endpoint creates 10 hypotheses in <30 seconds
- [ ] Listing endpoint supports pagination + filters
- [ ] Voting system tracks user feedback
- [ ] API documented with examples
- [ ] Integration test: generate → list → vote → bookmark

### Dependencies
- Phase 2 complete (semantic search + concept hierarchy)

### Risk Register

| Risk | Probability | Impact | Mitigation |
|------|-------------|--------|------------|
| LLM API rate limits | Medium | High | Implement queuing, use multiple API keys |
| LLM hallucinations | High | Medium | Validate against graph, add confidence scores |
| Hypothesis quality poor | Medium | High | Iterate on prompts, add human review |
| Generation too slow | Medium | Medium | Cache results, batch processing, async generation |
| API costs exceed budget | Low | Medium | Set daily limits, monitor usage, optimize prompts |

### Team Requirements
- **Backend Developer**: 8 person-weeks
  - LLM integration experience
  - Graph algorithms knowledge
- **Research Scientist**: 2 person-weeks
  - Validate hypothesis quality
  - Refine detection strategies

**Total Effort:** 8-10 person-weeks

---

## Phase 4: Polish & Scale (4 weeks)

### Goal
Production-ready system with UI, monitoring, optimization

### Deliverables
1. React dashboard with search interface
2. Interactive graph visualization (D3.js)
3. Hypothesis browser with filters
4. User authentication + accounts
5. Performance optimization (caching, indexing)
6. Monitoring + alerting (Prometheus + Grafana)
7. API documentation (Swagger)
8. Deployment scripts (Kubernetes)

### Demo
"Full end-to-end workflow: Sign in → Search 'quantum computing' → Explore citation graph → Generate hypotheses → Bookmark top 3 → Export to PDF. System handles 100 concurrent users, 200ms avg response time."

### Technical Tasks

#### Week 17-18: Frontend Development
**Tasks:**
- [ ] Set up Next.js project with TypeScript
- [ ] Install TailwindCSS + shadcn/ui components
- [ ] Build search interface with filters
- [ ] Create paper detail page with metadata
- [ ] Implement graph visualization (D3.js force-directed)
- [ ] Build hypothesis browser with cards
- [ ] Create hypothesis detail page
- [ ] Add user authentication (JWT)

**Subtasks:**
```typescript
// Frontend structure
frontend/src/
  app/
    page.tsx                    // Home + search
    papers/[id]/page.tsx        // Paper detail
    graph/page.tsx              // Graph explorer
    hypotheses/page.tsx         // Hypothesis browser
    hypotheses/[id]/page.tsx    // Hypothesis detail
  components/
    SearchBar.tsx
    PaperCard.tsx
    GraphVisualization.tsx      // D3.js component
    HypothesisCard.tsx
    FilterPanel.tsx
  lib/
    api.ts                      // API client
    auth.ts                     // Auth utilities

// Key libraries
npm install d3 @types/d3
npm install react-query
npm install lucide-react
npm install recharts  // For timeline charts
```

**Definition of Done:**
- [ ] All pages responsive (mobile + desktop)
- [ ] Graph visualization supports 1000+ nodes
- [ ] Search results load in <500ms
- [ ] UI follows modern design principles
- [ ] Accessibility: keyboard navigation, ARIA labels
- [ ] Unit tests for components (>70% coverage)

#### Week 19: Performance Optimization
**Tasks:**
- [ ] Add Redis caching for frequent queries
- [ ] Optimize PostgreSQL indexes
- [ ] Optimize Neo4j queries (EXPLAIN PLAN)
- [ ] Implement API response caching
- [ ] Add database connection pooling
- [ ] Optimize embedding search (HNSW tuning)
- [ ] Add CDN for static assets
- [ ] Implement lazy loading for large lists

**Subtasks:**
```python
# Caching strategy
from redis import Redis
from functools import wraps

redis_client = Redis(host='localhost', port=6379)

def cache_result(ttl: int = 3600):
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            cache_key = f"{func.__name__}:{args}:{kwargs}"
            cached = redis_client.get(cache_key)
            if cached:
                return json.loads(cached)
            
            result = await func(*args, **kwargs)
            redis_client.setex(cache_key, ttl, json.dumps(result))
            return result
        return wrapper
    return decorator

# PostgreSQL optimization
CREATE INDEX CONCURRENTLY idx_papers_published_date_desc 
  ON papers(published_date DESC);
CREATE INDEX CONCURRENTLY idx_papers_title_gin 
  ON papers USING gin(to_tsvector('english', title));

# Neo4j optimization
CREATE INDEX paper_arxiv_id FOR (p:Paper) ON (p.arxiv_id);
CREATE INDEX concept_normalized FOR (c:Concept) ON (c.normalized_name);

# Query optimization
// Before: 2000ms
MATCH (p:Paper)-[:CITES]->(cited:Paper)
RETURN p, cited

// After: 150ms (with index + limit)
MATCH (p:Paper {arxiv_id: $id})-[:CITES]->(cited:Paper)
RETURN cited
LIMIT 50
```

**Definition of Done:**
- [ ] API response time <200ms (p95)
- [ ] Search latency <300ms (p95)
- [ ] Graph queries <100ms (p95)
- [ ] Cache hit rate >60% for common queries
- [ ] Load test: 100 concurrent users, no errors

#### Week 20: Monitoring + Production Deployment
**Tasks:**
- [ ] Set up Prometheus for metrics collection
- [ ] Configure Grafana dashboards
- [ ] Add application logging (structured JSON)
- [ ] Implement health check endpoints
- [ ] Create alerting rules (error rate, latency)
- [ ] Write Kubernetes manifests
- [ ] Set up CI/CD pipeline (GitHub Actions)
- [ ] Create backup/restore scripts
- [ ] Write deployment documentation

**Subtasks:**
```yaml
# Kubernetes deployment
k8s/
  api-deployment.yaml
  postgres-statefulset.yaml
  neo4j-statefulset.yaml
  qdrant-deployment.yaml
  elasticsearch-statefulset.yaml
  ingress.yaml
  configmap.yaml
  secrets.yaml

# Prometheus metrics
from prometheus_client import Counter, Histogram

request_count = Counter('api_requests_total', 'Total API requests', ['method', 'endpoint'])
request_duration = Histogram('api_request_duration_seconds', 'Request duration')

@app.middleware("http")
async def metrics_middleware(request: Request, call_next):
    start = time.time()
    response = await call_next(request)
    duration = time.time() - start
    
    request_count.labels(method=request.method, endpoint=request.url.path).inc()
    request_duration.observe(duration)
    
    return response

# Grafana dashboard panels
- API request rate (requests/sec)
- API latency (p50, p95, p99)
- Error rate (%)
- Database connection pool usage
- Neo4j heap memory usage
- Ingestion queue depth
- Hypothesis generation rate

# Alerting rules
- API error rate > 5% for 5 minutes
- API p95 latency > 1 second for 5 minutes
- Database connection pool > 90% for 5 minutes
- Disk usage > 85%
```

**Definition of Done:**
- [ ] Prometheus scraping all services
- [ ] Grafana dashboards show key metrics
- [ ] Alerts fire correctly (test with simulated failures)
- [ ] Kubernetes deployment successful
- [ ] CI/CD pipeline deploys on merge to main
- [ ] Backup script tested (restore from backup)
- [ ] Documentation: deployment guide, runbook

### Dependencies
- Phase 3 complete (hypothesis engine)

### Risk Register

| Risk | Probability | Impact | Mitigation |
|------|-------------|--------|------------|
| Frontend performance issues | Medium | Medium | Code splitting, lazy loading, CDN |
| Kubernetes complexity | Medium | High | Start with Docker Compose, gradual migration |
| Monitoring overhead | Low | Low | Sample metrics, use efficient exporters |
| Production bugs | High | High | Staging environment, gradual rollout, rollback plan |
| Cost overruns | Low | Medium | Monitor cloud costs, set budget alerts |

### Team Requirements
- **Frontend Developer**: 6 person-weeks
  - React, TypeScript, D3.js
  - UI/UX design skills
- **DevOps Engineer**: 4 person-weeks
  - Kubernetes, monitoring, CI/CD
  - Cloud infrastructure experience

**Total Effort:** 8-10 person-weeks

---

## Summary Timeline

| Phase | Duration | Effort | Deliverable |
|-------|----------|--------|-------------|
| Phase 1: Foundation | 6 weeks | 12-14 pw | Working ingestion + basic graph + search |
| Phase 2: Intelligence | 5 weeks | 10-12 pw | Semantic search + concept hierarchy + temporal |
| Phase 3: Hypothesis Engine | 5 weeks | 8-10 pw | 4 gap detectors + LLM + validation |
| Phase 4: Polish & Scale | 4 weeks | 8-10 pw | UI + monitoring + production deployment |
| **Total** | **20 weeks** | **38-46 pw** | **Production-ready Research Nexus** |

**Team Composition:**
- **Solo developer:** 20 weeks @ 20 hrs/week = 400 hours
- **2-person team:** 10-12 weeks @ 20 hrs/week each = 400-480 hours

---

## Cost Projection

### Development Phase (20 weeks)
- **Infrastructure:** $0 (local Docker development)
- **API costs:** $20 (testing LLM integration)
- **Total:** $20

### Production (Monthly)
- **Cloud infrastructure:** $400-600
- **LLM API:** $10-50
- **Monitoring:** $0 (self-hosted Prometheus/Grafana)
- **Total:** $410-650/month

**Annual:** ~$5,000-8,000

---

## Success Metrics

### Phase 1
- [ ] 500K papers ingested successfully
- [ ] Search returns results in <200ms
- [ ] Entity extraction accuracy >70%

### Phase 2
- [ ] Semantic search outperforms keyword search (user study)
- [ ] Concept duplication reduced by >50%
- [ ] Temporal queries complete in <5 seconds

### Phase 3
- [ ] Generate 100+ hypotheses per domain
- [ ] Hypothesis quality rated ≥3.5/5 by domain experts
- [ ] Generation cost <$0.01 per hypothesis

### Phase 4
- [ ] System handles 100 concurrent users
- [ ] API uptime >99.5%
- [ ] User satisfaction ≥4/5 (post-launch survey)

---

## Maintenance & Future Work

### Post-Launch Maintenance (2-4 hrs/week)
- Monitor ingestion pipeline
- Review failed jobs in DLQ
- Update concept normalization rules
- Respond to user feedback

### Future Enhancements (Phase 5+)
1. **Multi-source ingestion:** PubMed, IEEE Xplore, ACM Digital Library
2. **Collaborative features:** User annotations, hypothesis discussions
3. **Advanced analytics:** Research trend forecasting, collaboration recommendations
4. **API marketplace:** Allow third-party integrations
5. **Mobile app:** iOS/Android for on-the-go research

---

## Appendix: Key Technologies Summary

| Component | Technology | Why |
|-----------|------------|-----|
| Backend | FastAPI | Fast, async, auto-docs |
| Frontend | Next.js | SSR, React, TypeScript |
| Database | PostgreSQL | Reliable, JSONB, full-featured |
| Graph DB | Neo4j | Best Cypher, APOC, community |
| Vector DB | Qdrant | Fast, free, self-hosted |
| Search | Elasticsearch | Industry standard, powerful |
| Storage | MinIO | S3-compatible, self-hosted |
| Cache | Redis | Fast, simple, battle-tested |
| Queue | Celery | Python-native, distributed |
| Monitoring | Prometheus + Grafana | Open-source, comprehensive |
| Orchestration | Kubernetes | Scalable, cloud-agnostic |
| CI/CD | GitHub Actions | Integrated, free for public repos |
