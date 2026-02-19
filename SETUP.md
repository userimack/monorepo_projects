# Research Nexus - Setup Guide

## Quick Start

### Prerequisites
- Docker and Docker Compose installed
- At least 8GB RAM available for Docker
- 20GB free disk space

### 1. Start Infrastructure

```bash
# Start all services
docker-compose up -d

# Check service health
docker-compose ps

# View logs
docker-compose logs -f api
```

Services will be available at:
- **API**: http://localhost:8000
- **API Docs**: http://localhost:8000/docs
- **Neo4j Browser**: http://localhost:7474 (user: neo4j, pass: nexuspass123)
- **Elasticsearch**: http://localhost:9200
- **MinIO Console**: http://localhost:9001 (user: minioadmin, pass: minioadmin123)
- **Qdrant Dashboard**: http://localhost:6333/dashboard

### 2. Test the API

```bash
# Health check
curl http://localhost:8000/health

# List papers (will be empty initially)
curl http://localhost:8000/api/v1/papers/

# Ingest papers from arXiv
curl -X POST http://localhost:8000/api/v1/ingest/arxiv \
  -H "Content-Type: application/json" \
  -d '{
    "categories": ["cs.AI"],
    "max_results": 10
  }'
```

### 3. Access Interactive API Documentation

Open http://localhost:8000/docs in your browser to explore all API endpoints with Swagger UI.

## Development Setup

### Backend Development

```bash
cd backend

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Download spaCy model
python -m spacy download en_core_web_sm

# Copy environment file
cp .env.example .env

# Run API locally (with Docker services running)
uvicorn api.main:app --reload
```

### Running Tests

```bash
cd backend
pytest tests/ -v
```

## Architecture Overview

```
┌─────────────┐     ┌──────────────┐     ┌─────────────┐
│   FastAPI   │────▶│  PostgreSQL  │     │   Neo4j     │
│     API     │     │  (Metadata)  │     │   (Graph)   │
└─────────────┘     └──────────────┘     └─────────────┘
       │                    │                     │
       ├────────────────────┼─────────────────────┤
       │                    │                     │
       ▼                    ▼                     ▼
┌─────────────┐     ┌──────────────┐     ┌─────────────┐
│Elasticsearch│     │    Qdrant    │     │    MinIO    │
│ (Search)    │     │  (Vectors)   │     │   (PDFs)    │
└─────────────┘     └──────────────┘     └─────────────┘
```

## Phase 1 Implementation Status

### ✅ Completed
- Docker Compose infrastructure with all services
- PostgreSQL database schema
- FastAPI application structure
- API routes for papers, search, ingest, hypotheses, graph
- arXiv fetcher service
- Basic service implementations

### 🚧 In Progress
- PDF parser service
- Entity extraction service
- Neo4j graph population
- Elasticsearch indexing

### 📋 Next Steps
1. Implement PDF parsing with PyMuPDF
2. Add entity extraction with spaCy + SciBERT
3. Create graph population service
4. Add background workers for processing queue
5. Implement full-text search with Elasticsearch

## Troubleshooting

### Services won't start
```bash
# Check Docker resources
docker system df

# Clean up old containers
docker-compose down -v
docker system prune -a

# Restart
docker-compose up -d
```

### Database connection errors
```bash
# Check PostgreSQL logs
docker-compose logs postgres

# Verify database is ready
docker-compose exec postgres pg_isready -U nexus_user
```

### Neo4j connection issues
```bash
# Check Neo4j logs
docker-compose logs neo4j

# Verify APOC plugin loaded
docker-compose exec neo4j cypher-shell -u neo4j -p nexuspass123 "RETURN apoc.version()"
```

## Configuration

Edit `backend/.env` to configure:
- Database connections
- API keys (Anthropic, OpenAI for hypothesis generation)
- Service endpoints

## Monitoring

```bash
# View all service logs
docker-compose logs -f

# View specific service
docker-compose logs -f api

# Check resource usage
docker stats
```

## Stopping Services

```bash
# Stop all services
docker-compose down

# Stop and remove volumes (WARNING: deletes all data)
docker-compose down -v
```

## Next Phase

See `ROADMAP.md` for Phase 2 implementation plan (Intelligence Layer with semantic search and concept hierarchy).
