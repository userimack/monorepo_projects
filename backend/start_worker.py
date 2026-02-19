#!/usr/bin/env python3
import asyncio
import logging
import sys
from services.worker import QueueWorker

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler('worker.log')
    ]
)

logger = logging.getLogger(__name__)

async def main():
    logger.info("Starting Research Nexus Background Worker")
    
    num_workers = int(sys.argv[1]) if len(sys.argv) > 1 else 3
    
    worker = QueueWorker(num_workers=num_workers)
    
    try:
        await worker.start()
    except KeyboardInterrupt:
        logger.info("Received shutdown signal")
        await worker.stop()
    except Exception as e:
        logger.error(f"Worker error: {e}", exc_info=True)
        sys.exit(1)

if __name__ == "__main__":
    asyncio.run(main())
