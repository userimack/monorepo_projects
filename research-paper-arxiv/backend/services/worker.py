import asyncio
import logging
from datetime import datetime
from typing import Optional
from uuid import UUID
import aiohttp
from dateutil import parser as date_parser
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy import select, update, text
from neo4j import AsyncGraphDatabase
from qdrant_client import QdrantClient
from minio import Minio

from api.config import get_settings
from services.pdf_parser import PDFParser
from services.entity_extractor import EntityExtractor
from services.graph_populator import GraphPopulator
from services.embedding_service import EmbeddingService
from services.vector_store import VectorStore

logger = logging.getLogger(__name__)

class PaperProcessor:
    def __init__(self):
        self.settings = get_settings()
        self.pdf_parser = PDFParser()
        self.entity_extractor = EntityExtractor()
        self.embedding_service = EmbeddingService()
        self.graph_populator = None
        self.vector_store = None
        self.minio_client = None
        self.session_maker = None
        
    async def initialize(self):
        await self.entity_extractor.initialize()
        await self.embedding_service.initialize()
        
        database_url = self.settings.DATABASE_URL.replace('postgresql://', 'postgresql+asyncpg://')
        engine = create_async_engine(database_url, echo=False, pool_pre_ping=True)
        self.session_maker = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
        
        # Initialize MinIO
        self.minio_client = Minio(
            self.settings.MINIO_ENDPOINT,
            access_key=self.settings.MINIO_ACCESS_KEY,
            secret_key=self.settings.MINIO_SECRET_KEY,
            secure=False
        )
        if not self.minio_client.bucket_exists("papers"):
            self.minio_client.make_bucket("papers")
        
        # Initialize Neo4j
        neo4j_driver = AsyncGraphDatabase.driver(
            self.settings.NEO4J_URI,
            auth=(self.settings.NEO4J_USER, self.settings.NEO4J_PASSWORD)
        )
        self.graph_populator = GraphPopulator(neo4j_driver)
        
        # Initialize Qdrant
        qdrant_client = QdrantClient(url=self.settings.QDRANT_URL)
        self.vector_store = VectorStore(qdrant_client)
        await self.vector_store.initialize()
        
        logger.info("PaperProcessor initialized with embeddings support")
    
    async def process_queue_item(self, queue_item: dict) -> bool:
        job_id = queue_item['id']
        source = queue_item['source']
        source_id = queue_item['source_id']
        metadata = queue_item.get('metadata', {})
        
        logger.info(f"Processing job {job_id}: {source}/{source_id}")
        
        try:
            async with self.session_maker() as session:
                await self._update_job_status(session, job_id, 'processing')
                
                paper_id = await self._create_or_update_paper(session, metadata)
                
                if metadata.get('pdf_url'):
                    pdf_content = await self._download_pdf(metadata['pdf_url'])
                    
                    if pdf_content:
                        pdf_path = await self._store_pdf(paper_id, pdf_content)
                        await self._update_paper_pdf_path(session, paper_id, pdf_path)
                        
                        parsed_data = await self.pdf_parser.parse_pdf_bytes(pdf_content)
                        
                        entities = await self.entity_extractor.extract_entities(
                            parsed_data['full_text'],
                            parsed_data['sections']
                        )
                        
                        await self._store_entities(session, paper_id, entities, parsed_data['sections'])
                        
                        if self.graph_populator:
                            await self.graph_populator.populate_paper(
                                paper_id=str(paper_id),
                                paper_data=metadata,
                                entities=entities
                            )
                
                # Generate and store embeddings (Phase 2)
                if self.embedding_service and self.vector_store:
                    try:
                        embedding = self.embedding_service.generate_paper_embedding(
                            title=metadata.get('title', ''),
                            abstract=metadata.get('abstract', '')
                        )
                        
                        self.vector_store.store_paper_embedding(
                            paper_id=str(paper_id),
                            embedding=embedding,
                            metadata={
                                'title': metadata.get('title'),
                                'abstract': metadata.get('abstract'),
                                'categories': metadata.get('categories', []),
                                'primary_category': metadata.get('primary_category'),
                                'published_date': str(metadata.get('published_date', ''))
                            }
                        )
                        logger.info(f"Generated and stored embedding for paper {paper_id}")
                    except Exception as e:
                        logger.warning(f"Failed to generate embedding for paper {paper_id}: {e}")
                
                await self._update_paper_status(session, paper_id, 'completed')
                await self._update_job_status(session, job_id, 'completed')
                await session.commit()
                
                logger.info(f"Successfully processed job {job_id}")
                return True
                
        except Exception as e:
            logger.error(f"Error processing job {job_id}: {e}", exc_info=True)
            
            async with self.session_maker() as session:
                retry_count = queue_item.get('retry_count', 0)
                max_retries = queue_item.get('max_retries', 3)
                
                if retry_count < max_retries:
                    await self._update_job_retry(session, job_id, retry_count + 1, str(e))
                else:
                    await self._move_to_dlq(session, queue_item, str(e))
                    await self._update_job_status(session, job_id, 'failed')
                
                await session.commit()
            
            return False
    
    async def _create_or_update_paper(self, session: AsyncSession, metadata: dict) -> UUID:
        arxiv_id = metadata.get('arxiv_id')
        
        # Parse dates from strings to datetime objects (remove timezone info for PostgreSQL)
        published_date = metadata.get('published_date')
        if isinstance(published_date, str):
            published_date = date_parser.parse(published_date).replace(tzinfo=None)
        elif published_date and hasattr(published_date, 'tzinfo') and published_date.tzinfo:
            published_date = published_date.replace(tzinfo=None)
        
        updated_date = metadata.get('updated_date')
        if isinstance(updated_date, str):
            updated_date = date_parser.parse(updated_date).replace(tzinfo=None)
        elif updated_date and hasattr(updated_date, 'tzinfo') and updated_date.tzinfo:
            updated_date = updated_date.replace(tzinfo=None)
        
        result = await session.execute(
            text("SELECT id FROM papers WHERE arxiv_id = :arxiv_id"),
            {"arxiv_id": arxiv_id}
        )
        existing = result.fetchone()
        
        if existing:
            paper_id = existing[0]
            
            await session.execute(
                text("""
                    UPDATE papers 
                    SET title = :title, abstract = :abstract, 
                        published_date = :published_date, updated_date = :updated_date,
                        categories = :categories, primary_category = :primary_category,
                        pdf_url = :pdf_url, doi = :doi,
                        ingestion_status = 'processing', updated_at = NOW()
                    WHERE id = :paper_id
                """),
                {
                    "paper_id": str(paper_id),
                    "title": metadata.get('title'),
                    "abstract": metadata.get('abstract'),
                    "published_date": published_date,
                    "updated_date": updated_date,
                    "categories": metadata.get('categories', []),
                    "primary_category": metadata.get('primary_category'),
                    "pdf_url": metadata.get('pdf_url'),
                    "doi": metadata.get('doi')
                }
            )
        else:
            result = await session.execute(
                text("""
                    INSERT INTO papers (arxiv_id, title, abstract, published_date, updated_date,
                                       categories, primary_category, pdf_url, doi, ingestion_status)
                    VALUES (:arxiv_id, :title, :abstract, :published_date, :updated_date,
                            :categories, :primary_category, :pdf_url, :doi, 'processing')
                    RETURNING id
                """),
                {
                    "arxiv_id": arxiv_id,
                    "title": metadata.get('title'),
                    "abstract": metadata.get('abstract'),
                    "published_date": published_date,
                    "updated_date": updated_date,
                    "categories": metadata.get('categories', []),
                    "primary_category": metadata.get('primary_category'),
                    "pdf_url": metadata.get('pdf_url'),
                    "doi": metadata.get('doi')
                }
            )
            paper_id = result.fetchone()[0]
        
        if metadata.get('authors'):
            await self._store_authors(session, paper_id, metadata['authors'])
        
        return paper_id
    
    async def _store_authors(self, session: AsyncSession, paper_id: UUID, authors: list):
        for idx, author_name in enumerate(authors):
            result = await session.execute(
                text("""
                    INSERT INTO authors (name, normalized_name)
                    VALUES (:name, :normalized_name)
                    ON CONFLICT (normalized_name) DO UPDATE SET name = :name
                    RETURNING id
                """),
                {
                    "name": author_name,
                    "normalized_name": author_name.lower().strip()
                }
            )
            author_id = result.fetchone()[0]
            
            await session.execute(
                text("""
                    INSERT INTO paper_authors (paper_id, author_id, author_position)
                    VALUES (:paper_id, :author_id, :position)
                    ON CONFLICT DO NOTHING
                """),
                {
                    "paper_id": str(paper_id),
                    "author_id": str(author_id),
                    "position": idx
                }
            )
    
    async def _download_pdf(self, pdf_url: str) -> Optional[bytes]:
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(pdf_url, timeout=aiohttp.ClientTimeout(total=60)) as resp:
                    if resp.status == 200:
                        return await resp.read()
                    else:
                        logger.warning(f"Failed to download PDF: {resp.status}")
                        return None
        except Exception as e:
            logger.error(f"Error downloading PDF from {pdf_url}: {e}")
            return None
    
    async def _store_pdf(self, paper_id: UUID, pdf_content: bytes) -> str:
        object_name = f"papers/{paper_id}.pdf"
        
        from io import BytesIO
        self.minio_client.put_object(
            "papers",
            object_name,
            BytesIO(pdf_content),
            len(pdf_content),
            content_type="application/pdf"
        )
        
        return object_name
    
    async def _store_entities(self, session: AsyncSession, paper_id: UUID, entities: dict, sections: dict):
        for entity_type, entity_list in entities.items():
            for entity in entity_list:
                section = entity.get('section', 'unknown')
                
                await session.execute(
                    text("""
                        INSERT INTO extracted_entities 
                        (paper_id, entity_type, entity_text, normalized_form, confidence, section)
                        VALUES (:paper_id, :entity_type, :entity_text, :normalized_form, :confidence, :section)
                    """),
                    {
                        "paper_id": str(paper_id),
                        "entity_type": entity_type,
                        "entity_text": entity['text'],
                        "normalized_form": entity['normalized'],
                        "confidence": entity.get('confidence', 0.5),
                        "section": section
                    }
                )
    
    async def _update_paper_pdf_path(self, session: AsyncSession, paper_id: UUID, pdf_path: str):
        await session.execute(
            text("UPDATE papers SET pdf_stored_path = :path WHERE id = :paper_id"),
            {"path": pdf_path, "paper_id": str(paper_id)}
        )
    
    async def _update_paper_status(self, session: AsyncSession, paper_id: UUID, status: str):
        await session.execute(
            text("UPDATE papers SET ingestion_status = :status, updated_at = NOW() WHERE id = :paper_id"),
            {"status": status, "paper_id": str(paper_id)}
        )
    
    async def _update_job_status(self, session: AsyncSession, job_id: str, status: str):
        update_data = {"status": status, "job_id": job_id}
        
        if status == 'processing':
            await session.execute(
                text("UPDATE ingestion_queue SET status = :status, started_at = NOW() WHERE id = :job_id"),
                update_data
            )
        elif status in ['completed', 'failed']:
            await session.execute(
                text("UPDATE ingestion_queue SET status = :status, completed_at = NOW() WHERE id = :job_id"),
                update_data
            )
        else:
            await session.execute(
                text("UPDATE ingestion_queue SET status = :status WHERE id = :job_id"),
                update_data
            )
    
    async def _update_job_retry(self, session: AsyncSession, job_id: str, retry_count: int, error_msg: str):
        await session.execute(
            text("""
                UPDATE ingestion_queue 
                SET status = 'pending', retry_count = :retry_count, 
                    error_message = :error_msg, scheduled_at = NOW() + INTERVAL '5 minutes'
                WHERE id = :job_id
            """),
            {"job_id": job_id, "retry_count": retry_count, "error_msg": error_msg}
        )
    
    async def _move_to_dlq(self, session: AsyncSession, queue_item: dict, error_msg: str):
        await session.execute(
            text("""
                INSERT INTO dead_letter_queue (original_job_id, source, source_id, error_message, metadata)
                VALUES (:job_id, :source, :source_id, :error_msg, :metadata)
            """),
            {
                "job_id": queue_item['id'],
                "source": queue_item['source'],
                "source_id": queue_item['source_id'],
                "error_msg": error_msg,
                "metadata": queue_item.get('metadata', {})
            }
        )


class QueueWorker:
    def __init__(self, num_workers: int = 3):
        self.num_workers = num_workers
        self.processor = PaperProcessor()
        self.running = False
        self.settings = get_settings()
        
    async def start(self):
        await self.processor.initialize()
        self.running = True
        
        logger.info(f"Starting {self.num_workers} workers")
        
        workers = [
            asyncio.create_task(self._worker(i))
            for i in range(self.num_workers)
        ]
        
        await asyncio.gather(*workers)
    
    async def stop(self):
        self.running = False
        logger.info("Stopping workers")
    
    async def _worker(self, worker_id: int):
        logger.info(f"Worker {worker_id} started")
        
        while self.running:
            try:
                queue_item = await self._fetch_next_job()
                
                if queue_item:
                    await self.processor.process_queue_item(queue_item)
                else:
                    await asyncio.sleep(5)
                    
            except Exception as e:
                logger.error(f"Worker {worker_id} error: {e}", exc_info=True)
                await asyncio.sleep(10)
        
        logger.info(f"Worker {worker_id} stopped")
    
    async def _fetch_next_job(self) -> Optional[dict]:
        database_url = self.settings.DATABASE_URL.replace('postgresql://', 'postgresql+asyncpg://')
        engine = create_async_engine(database_url, echo=False)
        
        async with engine.begin() as conn:
            result = await conn.execute(
                text("""
                    UPDATE ingestion_queue
                    SET status = 'processing'
                    WHERE id = (
                        SELECT id FROM ingestion_queue
                        WHERE status = 'pending' AND scheduled_at <= NOW()
                        ORDER BY priority DESC, scheduled_at ASC
                        LIMIT 1
                        FOR UPDATE SKIP LOCKED
                    )
                    RETURNING id, source, source_id, metadata, retry_count, max_retries
                """)
            )
            row = result.fetchone()
            
            if row:
                return {
                    'id': str(row[0]),
                    'source': row[1],
                    'source_id': row[2],
                    'metadata': row[3] or {},
                    'retry_count': row[4] or 0,
                    'max_retries': row[5] or 3
                }
        
        await engine.dispose()
        return None


async def main():
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    worker = QueueWorker(num_workers=3)
    
    try:
        await worker.start()
    except KeyboardInterrupt:
        logger.info("Received shutdown signal")
        await worker.stop()


if __name__ == "__main__":
    asyncio.run(main())
