from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import declarative_base
from neo4j import AsyncGraphDatabase
from elasticsearch import AsyncElasticsearch
from qdrant_client import QdrantClient
from minio import Minio
import redis.asyncio as aioredis
import logging

from api.config import get_settings

logger = logging.getLogger(__name__)

Base = declarative_base()

class DatabaseManager:
    def __init__(self):
        self.settings = get_settings()
        self.pg_engine = None
        self.pg_session_maker = None
        self.neo4j_driver = None
        self.es_client = None
        self.qdrant_client = None
        self.minio_client = None
        self.redis_client = None
    
    async def init_postgres(self):
        database_url = self.settings.DATABASE_URL.replace('postgresql://', 'postgresql+asyncpg://')
        self.pg_engine = create_async_engine(database_url, echo=False, pool_pre_ping=True)
        self.pg_session_maker = async_sessionmaker(
            self.pg_engine, 
            class_=AsyncSession, 
            expire_on_commit=False
        )
        logger.info("PostgreSQL connection initialized")
    
    async def init_neo4j(self):
        self.neo4j_driver = AsyncGraphDatabase.driver(
            self.settings.NEO4J_URI,
            auth=(self.settings.NEO4J_USER, self.settings.NEO4J_PASSWORD)
        )
        await self.neo4j_driver.verify_connectivity()
        logger.info("Neo4j connection initialized")
    
    async def init_elasticsearch(self):
        self.es_client = AsyncElasticsearch([self.settings.ELASTICSEARCH_URL])
        await self.es_client.info()
        logger.info("Elasticsearch connection initialized")
    
    def init_qdrant(self):
        self.qdrant_client = QdrantClient(url=self.settings.QDRANT_URL)
        logger.info("Qdrant connection initialized")
    
    def init_minio(self):
        endpoint = self.settings.MINIO_ENDPOINT
        self.minio_client = Minio(
            endpoint,
            access_key=self.settings.MINIO_ACCESS_KEY,
            secret_key=self.settings.MINIO_SECRET_KEY,
            secure=False
        )
        
        if not self.minio_client.bucket_exists("papers"):
            self.minio_client.make_bucket("papers")
        logger.info("MinIO connection initialized")
    
    async def init_redis(self):
        self.redis_client = await aioredis.from_url(
            self.settings.REDIS_URL,
            encoding="utf-8",
            decode_responses=True
        )
        await self.redis_client.ping()
        logger.info("Redis connection initialized")
    
    async def close_all(self):
        if self.pg_engine:
            await self.pg_engine.dispose()
        if self.neo4j_driver:
            await self.neo4j_driver.close()
        if self.es_client:
            await self.es_client.close()
        if self.redis_client:
            await self.redis_client.close()
        logger.info("All database connections closed")

db_manager = DatabaseManager()

async def init_db():
    try:
        await db_manager.init_postgres()
        await db_manager.init_neo4j()
        await db_manager.init_elasticsearch()
        db_manager.init_qdrant()
        db_manager.init_minio()
        await db_manager.init_redis()
    except Exception as e:
        logger.error(f"Database initialization error: {e}")
        raise

async def close_db():
    await db_manager.close_all()

async def get_db_session():
    async with db_manager.pg_session_maker() as session:
        yield session

def get_neo4j_driver():
    return db_manager.neo4j_driver

def get_es_client():
    return db_manager.es_client

def get_qdrant_client():
    return db_manager.qdrant_client

def get_minio_client():
    return db_manager.minio_client

async def get_redis_client():
    return db_manager.redis_client
