from pydantic_settings import BaseSettings
from functools import lru_cache

class Settings(BaseSettings):
    DATABASE_URL: str
    NEO4J_URI: str
    NEO4J_USER: str
    NEO4J_PASSWORD: str
    ELASTICSEARCH_URL: str
    QDRANT_URL: str
    MINIO_ENDPOINT: str
    MINIO_ACCESS_KEY: str
    MINIO_SECRET_KEY: str
    REDIS_URL: str
    
    SECRET_KEY: str = "dev-secret-key-change-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    
    ARXIV_API_URL: str = "http://export.arxiv.org/api/query"
    SEMANTIC_SCHOLAR_API_URL: str = "https://api.semanticscholar.org/v1"
    OPENALEX_API_URL: str = "https://api.openalex.org"
    
    ANTHROPIC_API_KEY: str = ""
    OPENAI_API_KEY: str = ""
    
    class Config:
        env_file = ".env"
        case_sensitive = True

@lru_cache()
def get_settings() -> Settings:
    return Settings()
