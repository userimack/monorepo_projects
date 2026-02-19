# Research Nexus: System Architecture Document

## Executive Summary

Research Nexus is an AI-powered research intelligence platform that ingests scientific papers, constructs a multi-dimensional knowledge graph, and generates testable research hypotheses. Target: 500K papers initial load, 2K papers/day incremental, $500-2000/month budget.

**Core Stack:** Python 3.11 (FastAPI), TypeScript (Next.js), Neo4j, Qdrant, Elasticsearch, PostgreSQL, MinIO

---

## Component A: Paper Ingestion Pipeline

### Technology Choices

**Data Sources:**
- **arXiv API** (primary): Free, 500K+ papers, no rate limits for bulk
- **Semantic Scholar API**: Free tier (100 req/5min), rich citation data
- **OpenAlex API**: Free, 250M+ works, institutional data
- **CrossRef**: DOI resolution, metadata validation

**Processing Stack:**
- **PyMuPDF**: 3x faster than PyPDF2, better extraction
- **SciBERT + spaCy 3.7**: NER with F1 ~0.85, production-ready
- **PostgreSQL**: Metadata storage with JSONB flexibility
- **MinIO**: S3-compatible object storage for PDFs
- **Elasticsearch**: Full-text search with scientific analyzer

### Data Models

**PostgreSQL Core Tables:**

```sql
CREATE TABLE papers (
    id UUID PRIMARY KEY,
    arxiv_id VARCHAR(50) UNIQUE,
    doi VARCHAR(255),
    title TEXT NOT NULL,
    abstract TEXT,
    published_date TIMESTAMP,
    categories TEXT[],
    ingestion_status VARCHAR(20),
    metadata JSONB
);

CREATE TABLE authors (
    id UUID PRIMARY KEY,
    name VARCHAR(255),
    normalized_name VARCHAR(255),
    semantic_scholar_id VARCHAR(50),
    h_index INTEGER
);

CREATE TABLE paper_authors (
    paper_id UUID REFERENCES papers(id),
    author_id UUID REFERENCES authors(id),
    author_position INTEGER,
    PRIMARY KEY (paper_id, author_id)
);

CREATE TABLE extracted_entities (
    id UUID PRIMARY KEY,
    paper_id UUID REFERENCES papers(id),
    entity_type VARCHAR(50),
    entity_text TEXT,
    normalized_form TEXT,
    confidence FLOAT
);

CREATE TABLE ingestion_queue (
    id UUID PRIMARY KEY,
    source VARCHAR(50),
    source_id VARCHAR(255),
    priority INTEGER DEFAULT 5,
    retry_count INTEGER DEFAULT 0,
    status VARCHAR(20),
    scheduled_at TIMESTAMP
);
```

### Deduplication Strategy

Three-level cascade:
1. **Exact ID match** (arXiv ID, DOI) - O(1) PostgreSQL lookup
2. **Title similarity** - Levenshtein distance > 0.9
3. **Content fingerprint** - MinHash LSH on abstract (Jaccard > 0.85)

### Error Handling

- **Dead Letter Queue**: Failed jobs after 3 retries with exponential backoff (60s, 300s, 900s)
- **Retry logic**: Transient failures (API rate limits, network) auto-retry
- **Monitoring**: Track ingestion rate, error types, queue depth

### Scaling

**Current bottleneck:** PDF parsing (CPU-bound)
- **Solution:** 10 Celery workers @ 2 vCPU = 200 papers/hour
- **Next bottleneck:** Entity extraction → GPU workers (T4 @ $250/month) = 500 papers/hour

---

## Component B: Knowledge Graph Layer

### Technology Choice: Neo4j Community Edition

**Why Neo4j:**
- Free for <32GB RAM ($0 cost)
- Cypher query language optimized for graph traversals
- 10-100x faster than SQL for 3+ hop queries
- APOC library with 450+ graph algorithms

**vs Alternatives:**
- Amazon Neptune: $73/month minimum, vendor lock-in
- ArangoDB: Slower graph traversals, smaller ecosystem
- TigerGraph: Overkill for 500K papers, complex setup

### Graph Schema

**Node Types:**

```cypher
(:Paper {
  id: UUID,
  arxiv_id: String,
  title: String,
  abstract: String,
  published_date: DateTime,
  citation_count: Integer,
  categories: [String]
})

(:Author {
  id: UUID,
  name: String,
  normalized_name: String,
  h_index: Integer
})

(:Concept {
  id: UUID,
  name: String,
  normalized_name: String,
  aliases: [String],
  first_seen: DateTime,
  paper_count: Integer
})

(:Method {id: UUID, name: String, category: String})
(:Dataset {id: UUID, name: String, modality: String})
(:Problem {id: UUID, name: String, domain: String})
(:Institution {id: UUID, name: String, country: String})
(:Venue {id: UUID, name: String, h5_index: Integer})
```

**Edge Types:**

```cypher
(:Paper)-[:CITES {timestamp: DateTime, context: String}]->(:Paper)
(:Author)-[:AUTHORED {position: Integer}]->(:Paper)
(:Author)-[:CO_AUTHORED {paper_count: Integer}]->(:Author)
(:Paper)-[:USES_CONCEPT {relevance_score: Float}]->(:Concept)
(:Paper)-[:USES_METHOD {is_novel: Boolean}]->(:Method)
(:Paper)-[:ADDRESSES_PROBLEM]->(:Problem)
(:Author)-[:AFFILIATED_WITH]->(:Institution)
(:Concept)-[:SUBCONCEPT_OF]->(:Concept)
```

### Vector Embedding Layer: Qdrant

**Why Qdrant:**
- Self-hosted = $0 (vs Pinecone $70/month)
- 10x faster than Pinecone for <10M vectors
- HNSW algorithm, filtering, payload indexing

**Embedding Strategy:**
- Model: `allenai/specter2` (768-dim, trained on scientific papers)
- Collections: `papers` (title + abstract), `concepts` (definitions)
- Search: Cosine similarity with metadata filtering

### Concept Normalization

**Challenge:** "GAN" = "Generative Adversarial Network" = "generative adversarial nets"

**Solution:**
1. Lowercase + strip whitespace
2. Fuzzy match against existing (fuzz.ratio > 85)
3. If no match, create new concept with alias tracking
4. Periodic deduplication job merges similar concepts

### Temporal Tracking

**Citation Velocity:**
```cypher
MATCH (p:Paper)-[c:CITES]->(cited:Paper)
WHERE cited.published_date > datetime() - duration({years: 2})
WITH cited, count(c) as citations,
     duration.between(cited.published_date, datetime()).months as months
SET cited.citation_velocity = toFloat(citations) / months
```

**Concept Emergence:**
```cypher
MATCH (c:Concept)<-[r:USES_CONCEPT]-(p:Paper)
WHERE c.first_seen > datetime() - duration({years: 1})
WITH c, collect(p.published_date) as dates
WITH c, [d IN dates WHERE d > datetime() - duration({months: 6})] as recent
WHERE size(recent) > size(dates) * 0.6
RETURN c.name, size(recent) as growth_rate
```

### Scaling

**Current:** 500K papers, 1M authors, 100K concepts = ~2M nodes, ~10M edges
- Memory: 4GB heap + 8GB page cache
- Query performance: <100ms for 3-hop

**Scale to 5M papers:** 40GB heap + 80GB page cache
- Option 1: Neo4j Enterprise (sharding) = $3K/year
- Option 2: Migrate to TigerGraph Cloud = $500/month

---

## Component C: Hypothesis Generation Engine

### Strategy 1: Method Transfer

**Find methods successful in domain A, not applied to similar problems in domain B**

```cypher
MATCH (source:Paper)-[:USES_METHOD]->(m:Method)
MATCH (source)-[:USES_CONCEPT]->(sc:Concept {name: $source_domain})
WITH m, count(source) as usage, avg(source.citation_count) as avg_cites
WHERE usage > 5 AND avg_cites > 10

MATCH (target:Paper)-[:ADDRESSES_PROBLEM]->(p:Problem)
MATCH (target)-[:USES_CONCEPT]->(tc:Concept {name: $target_domain})
WHERE NOT EXISTS {(target)-[:USES_METHOD]->(m)}

RETURN m.name, p.name, usage, avg_cites
ORDER BY usage * avg_cites DESC
```

### Strategy 2: Combination Gaps

**Find concept pairs frequently co-cited but never combined in single paper**

```cypher
MATCH (p1:Paper)-[:CITES]->(cited)<-[:CITES]-(p2:Paper)
MATCH (p1)-[:USES_CONCEPT]->(c1:Concept)
MATCH (p2)-[:USES_CONCEPT]->(c2:Concept)
WHERE c1 <> c2 AND id(c1) < id(c2)

WITH c1, c2, count(cited) as cocitations
WHERE cocitations >= 5

WHERE NOT EXISTS {
    MATCH (p:Paper)-[:USES_CONCEPT]->(c1)
    MATCH (p)-[:USES_CONCEPT]->(c2)
}

RETURN c1.name, c2.name, cocitations
ORDER BY cocitations DESC
```

### Strategy 3: Contradiction Resolution

**Find papers addressing same problem with conflicting results**

```cypher
MATCH (p1:Paper)-[:ADDRESSES_PROBLEM]->(prob:Problem)
MATCH (p2:Paper)-[:ADDRESSES_PROBLEM]->(prob)
WHERE p1 <> p2 AND id(p1) < id(p2)

MATCH (p1)-[:USES_METHOD]->(m1:Method)
MATCH (p2)-[:USES_METHOD]->(m2:Method)
WHERE m1 <> m2

RETURN prob.name, p1.title, p2.title, m1.name, m2.name
```

Then use LLM to detect contradictions in abstracts and generate reconciliation hypotheses.

### Strategy 4: Extension Gaps

**Find highly-cited papers with few follow-up extensions**

```cypher
MATCH (p:Paper)
WHERE p.citation_count >= 100
  AND p.published_date < datetime() - duration({years: 2})

MATCH (citing:Paper)-[:CITES]->(p)
WITH p, count(citing) as total_cites

MATCH (p)-[:USES_METHOD]->(m:Method)
OPTIONAL MATCH (ext:Paper)-[:CITES]->(p)
OPTIONAL MATCH (ext)-[:USES_METHOD]->(m)

WITH p, total_cites, count(ext) as extensions
WHERE toFloat(extensions) / total_cites < 0.3

RETURN p.title, p.citation_count, extensions
ORDER BY p.citation_count DESC
```

### LLM Integration

**Model:** Claude 3.5 Sonnet or GPT-4
**Usage:** Hypothesis articulation, validation, experiment design
**Cost estimate:** ~$0.01 per hypothesis × 1000 hypotheses/month = $10/month

**Prompt Template:**

```python
prompt = f"""You are a research scientist analyzing research gaps.

Context: {context}
Evidence: {evidence}

Generate a research hypothesis.

Output JSON:
{{
  "title": "Brief title",
  "statement": "Formal hypothesis statement",
  "rationale": "Why this might work",
  "suggested_experiment": "Experiment design",
  "required_expertise": ["expertise1", "expertise2"],
  "estimated_timeline": "X months",
  "estimated_cost": "low/medium/high"
}}
"""
```

### Validation Pipeline

Each hypothesis scored on:
- **Novelty** (0-1): Based on existing literature coverage
- **Testability** (0-1): Can it be experimentally validated?
- **Feasibility** (0-1): Resource requirements, technical complexity
- **Impact** (low/medium/high): Potential contribution to field

**Ranking:** `score = 0.4 * novelty + 0.3 * testability + 0.3 * feasibility`

### Output Format

```json
{
  "id": "uuid",
  "type": "method_transfer|combination_gap|contradiction_resolution|extension_gap",
  "title": "Applying Graph Neural Networks to Protein Folding",
  "statement": "GNNs can improve protein structure prediction accuracy by 15%",
  "rationale": "GNNs excel at relational data; proteins are molecular graphs",
  "evidence": {
    "source_papers": ["arxiv:1234.5678"],
    "supporting_metrics": {"gnn_success_rate": 0.85}
  },
  "suggested_experiment": "Train GNN on AlphaFold dataset, compare RMSD",
  "required_expertise": ["deep learning", "structural biology"],
  "estimated_timeline": "6 months",
  "estimated_cost": "medium",
  "novelty_score": 0.92,
  "testability_score": 0.88,
  "feasibility_score": 0.75,
  "overall_score": 0.85,
  "generated_at": "2024-01-15T10:30:00Z"
}
```

---

## Component D: API & Interface Layer

### REST API (FastAPI)

**Key Endpoints:**

```python
POST   /api/v1/ingest              # Trigger paper ingestion
GET    /api/v1/papers              # List/search papers
GET    /api/v1/papers/{id}         # Paper details
GET    /api/v1/search              # Semantic search
POST   /api/v1/graph/query         # Custom Cypher queries
GET    /api/v1/graph/explore       # Graph neighborhood
POST   /api/v1/hypotheses/generate # Generate hypotheses
GET    /api/v1/hypotheses          # List hypotheses
GET    /api/v1/hypotheses/{id}     # Hypothesis details
POST   /api/v1/hypotheses/{id}/vote # Vote on hypothesis
```

**Example Request/Response:**

```json
POST /api/v1/hypotheses/generate
{
  "strategy": "method_transfer",
  "source_domain": "computer vision",
  "target_domain": "drug discovery",
  "limit": 10
}

Response 200:
{
  "hypotheses": [
    {
      "id": "uuid",
      "title": "...",
      "overall_score": 0.85,
      ...
    }
  ],
  "count": 10,
  "generation_time_ms": 2340
}
```

### Authentication & Rate Limiting

```python
from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer
import redis

security = HTTPBearer()
redis_client = redis.Redis()

async def rate_limit(token: str = Depends(security)):
    key = f"rate_limit:{token.credentials}"
    count = redis_client.incr(key)
    if count == 1:
        redis_client.expire(key, 3600)
    if count > 1000:  # 1000 requests/hour
        raise HTTPException(429, "Rate limit exceeded")
    return token
```

### Frontend (Next.js + React)

**Pages:**
- `/` - Search interface
- `/papers/{id}` - Paper detail with citation graph
- `/graph` - Interactive graph explorer (D3.js force-directed)
- `/hypotheses` - Hypothesis browser with filters
- `/hypotheses/{id}` - Hypothesis detail with evidence

**Key Libraries:**
- **D3.js**: Graph visualization
- **React Query**: Data fetching, caching
- **TailwindCSS**: Styling
- **shadcn/ui**: Component library

---

## Infrastructure & Deployment

### Development (Docker Compose)

```yaml
services:
  api:
    build: ./backend
    ports: ["8000:8000"]
    depends_on: [postgres, neo4j, qdrant, elasticsearch]
  
  postgres:
    image: postgres:16
    volumes: ["pgdata:/var/lib/postgresql/data"]
  
  neo4j:
    image: neo4j:5.15-community
    environment:
      NEO4J_AUTH: neo4j/password
      NEO4J_PLUGINS: '["apoc"]'
    volumes: ["neo4jdata:/data"]
  
  qdrant:
    image: qdrant/qdrant:latest
    volumes: ["qdrantdata:/qdrant/storage"]
  
  elasticsearch:
    image: elasticsearch:8.11.0
    environment:
      discovery.type: single-node
    volumes: ["esdata:/usr/share/elasticsearch/data"]
  
  minio:
    image: minio/minio
    command: server /data
    volumes: ["miniodata:/data"]
  
  frontend:
    build: ./frontend
    ports: ["3000:3000"]
```

### Production (Kubernetes-ready)

**Resource Requirements:**
- API: 2 pods × 2 vCPU, 4GB RAM
- Workers: 5 pods × 2 vCPU, 4GB RAM
- PostgreSQL: 4 vCPU, 16GB RAM, 500GB SSD
- Neo4j: 4 vCPU, 16GB RAM, 200GB SSD
- Qdrant: 2 vCPU, 8GB RAM, 100GB SSD
- Elasticsearch: 4 vCPU, 16GB RAM, 500GB SSD
- MinIO: 2 vCPU, 4GB RAM, 2TB HDD

**Total:** ~20 vCPU, 72GB RAM, 3.3TB storage

**Cost Estimate (DigitalOcean):**
- Droplets: $160/month (4× $40 droplets)
- Managed PostgreSQL: $120/month
- Managed Kubernetes: $12/month
- Block Storage: $100/month (1TB @ $0.10/GB)
- **Total: ~$400/month**

### CI/CD Pipeline (GitHub Actions)

```yaml
name: Deploy
on:
  push:
    branches: [main]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - name: Run tests
        run: |
          docker-compose up -d
          pytest tests/
  
  deploy:
    needs: test
    runs-on: ubuntu-latest
    steps:
      - name: Deploy to Kubernetes
        run: |
          kubectl apply -f k8s/
          kubectl rollout status deployment/api
```

---

## Cost Breakdown

### Infrastructure
- **Development:** $0 (local Docker)
- **Production:** $400-600/month (cloud VMs + storage)

### API Costs
- **arXiv:** $0 (free)
- **Semantic Scholar:** $0 (free tier sufficient)
- **OpenAlex:** $0 (free)
- **LLM (Claude/GPT):** $10-50/month (hypothesis generation)

### Compute
- **GPU workers (optional):** $250/month (1× T4)

**Total: $500-900/month** (within budget)

---

## Failure Modes & Mitigation

| Component | Failure Mode | Impact | Mitigation |
|-----------|--------------|--------|------------|
| Ingestion | API rate limit | Slowdown | Exponential backoff, caching |
| PostgreSQL | Connection exhaustion | Service down | Connection pooling (max 100) |
| Neo4j | Memory overflow | Crash | Heap tuning, query limits |
| Qdrant | Index corruption | Search failure | Daily backups, replication |
| Elasticsearch | Shard failure | Partial results | Replica shards (1 per primary) |
| LLM API | Rate limit | No hypotheses | Request queuing, retry logic |

---

## Summary

Research Nexus architecture balances cost, performance, and scalability:
- **Open-source first:** Neo4j Community, Qdrant, Elasticsearch = $0 licensing
- **Proven technologies:** PostgreSQL, FastAPI, Next.js = mature ecosystems
- **Horizontal scaling:** Stateless API, worker pools = easy to scale
- **Budget-conscious:** $500-900/month for 500K papers, 2K/day ingestion

**Key trade-offs:**
- Self-hosted vs managed services → Saving $500+/month, accepting ops complexity
- Community vs Enterprise Neo4j → Free but limited to 32GB RAM
- CPU vs GPU workers → Starting CPU-only, GPU optional for 2.5x speedup
