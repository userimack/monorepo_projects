import asyncio
import aiohttp
import time
from datetime import datetime
import statistics

BASE_URL = "http://localhost:8000"

class LoadTester:
    def __init__(self):
        self.results = {
            "total_papers": 0,
            "successful": 0,
            "failed": 0,
            "start_time": None,
            "end_time": None,
            "latencies": []
        }
    
    async def ingest_papers_batch(self, categories, max_results):
        """Ingest a batch of papers from arXiv"""
        async with aiohttp.ClientSession() as session:
            payload = {
                "categories": categories,
                "max_results": max_results
            }
            
            start = time.time()
            try:
                async with session.post(
                    f"{BASE_URL}/api/v1/ingest/arxiv",
                    json=payload,
                    timeout=aiohttp.ClientTimeout(total=30)
                ) as resp:
                    latency = (time.time() - start) * 1000
                    self.results["latencies"].append(latency)
                    
                    if resp.status == 200:
                        data = await resp.json()
                        papers_queued = data.get("papers_queued", 0)
                        self.results["successful"] += papers_queued
                        self.results["total_papers"] += papers_queued
                        return papers_queued, data.get("job_id")
                    else:
                        self.results["failed"] += max_results
                        return 0, None
            except Exception as e:
                print(f"Error ingesting batch: {e}")
                self.results["failed"] += max_results
                return 0, None
    
    async def check_queue_status(self):
        """Check the ingestion queue status"""
        async with aiohttp.ClientSession() as session:
            try:
                async with session.get(f"{BASE_URL}/api/v1/ingest/queue") as resp:
                    if resp.status == 200:
                        return await resp.json()
            except Exception as e:
                print(f"Error checking queue: {e}")
            return None
    
    async def run_load_test(self, target_papers=100, batch_size=10):
        """Run load test to ingest target number of papers"""
        print("=" * 70)
        print(f"Research Nexus - Load Test")
        print(f"Target: {target_papers} papers | Batch size: {batch_size}")
        print("=" * 70)
        
        self.results["start_time"] = datetime.now()
        
        # Calculate number of batches needed
        num_batches = (target_papers + batch_size - 1) // batch_size
        
        print(f"\n📥 Ingesting papers in {num_batches} batches...")
        
        # Use different categories to get diverse papers
        categories_list = [
            ["cs.AI"],
            ["cs.LG"],
            ["cs.CL"],
            ["cs.CV"],
            ["cs.NE"],
        ]
        
        job_ids = []
        
        for i in range(num_batches):
            categories = categories_list[i % len(categories_list)]
            papers_in_batch = min(batch_size, target_papers - self.results["total_papers"])
            
            print(f"\nBatch {i+1}/{num_batches}: Requesting {papers_in_batch} papers from {categories}")
            
            papers_queued, job_id = await self.ingest_papers_batch(categories, papers_in_batch)
            
            if job_id:
                job_ids.append(job_id)
                print(f"  ✓ Queued {papers_queued} papers (Job: {job_id[:8]}...)")
            else:
                print(f"  ✗ Failed to queue papers")
            
            # Small delay between batches to avoid overwhelming the API
            await asyncio.sleep(0.5)
            
            if self.results["total_papers"] >= target_papers:
                break
        
        self.results["end_time"] = datetime.now()
        
        # Check final queue status
        print("\n📊 Checking queue status...")
        await asyncio.sleep(1)
        queue_status = await self.check_queue_status()
        
        # Print results
        self.print_results(queue_status)
        
        return self.results
    
    def print_results(self, queue_status=None):
        """Print load test results"""
        duration = (self.results["end_time"] - self.results["start_time"]).total_seconds()
        
        print("\n" + "=" * 70)
        print("LOAD TEST RESULTS")
        print("=" * 70)
        
        print(f"\n📈 Ingestion Metrics:")
        print(f"  Total papers queued: {self.results['total_papers']}")
        print(f"  Successful: {self.results['successful']}")
        print(f"  Failed: {self.results['failed']}")
        print(f"  Duration: {duration:.2f} seconds")
        print(f"  Throughput: {self.results['total_papers'] / duration:.2f} papers/second")
        
        if self.results["latencies"]:
            print(f"\n⏱️  API Latency:")
            print(f"  Min: {min(self.results['latencies']):.2f}ms")
            print(f"  Max: {max(self.results['latencies']):.2f}ms")
            print(f"  Mean: {statistics.mean(self.results['latencies']):.2f}ms")
            print(f"  Median: {statistics.median(self.results['latencies']):.2f}ms")
        
        if queue_status:
            print(f"\n📋 Queue Status:")
            stats = queue_status.get("queue_stats", {})
            for status, count in stats.items():
                print(f"  {status}: {count}")
            print(f"  Total in queue: {queue_status.get('total', 0)}")
        
        print("\n💡 Next Steps:")
        print("  1. Start background worker: python start_worker.py 3")
        print("  2. Monitor processing: curl http://localhost:8000/api/v1/ingest/queue")
        print("  3. Check processed papers: curl http://localhost:8000/api/v1/papers/")
        
        print("\n" + "=" * 70)

async def main():
    tester = LoadTester()
    
    # Run load test with 100 papers
    results = await tester.run_load_test(target_papers=100, batch_size=10)
    
    # Verify results
    if results["total_papers"] >= 90:  # Allow some margin
        print("\n✅ Load test PASSED - Successfully queued papers for processing")
        return 0
    else:
        print(f"\n❌ Load test FAILED - Only queued {results['total_papers']} papers")
        return 1

if __name__ == "__main__":
    exit_code = asyncio.run(main())
    exit(exit_code)
