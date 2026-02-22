from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import logging

from api.config import get_settings
from api.database import init_db, close_db
from api.routes import papers, search, ingest, hypotheses, graph, semantic, temporal, hypothesis_v2

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting Research Nexus API...")
    await init_db()
    yield
    logger.info("Shutting down Research Nexus API...")
    await close_db()

app = FastAPI(
    title="Research Nexus API",
    description="AI-powered research intelligence platform",
    version="0.1.0",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(papers.router, prefix="/api/v1/papers", tags=["papers"])
app.include_router(search.router, prefix="/api/v1/search", tags=["search"])
app.include_router(ingest.router, prefix="/api/v1/ingest", tags=["ingest"])
app.include_router(hypotheses.router, prefix="/api/v1/hypotheses", tags=["hypotheses"])
app.include_router(graph.router, prefix="/api/v1/graph", tags=["graph"])
app.include_router(semantic.router, prefix="/api/v1/semantic", tags=["semantic-search"])
app.include_router(temporal.router, prefix="/api/v1/temporal", tags=["temporal-analysis"])
app.include_router(hypothesis_v2.router, prefix="/api/v1/hypothesis-engine", tags=["hypothesis-engine"])

@app.get("/")
async def root():
    return {
        "name": "Research Nexus API",
        "version": "0.1.0",
        "status": "running"
    }

@app.get("/health")
async def health_check():
    return {"status": "healthy"}
