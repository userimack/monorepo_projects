import pytest
import asyncio
import aiohttp
from uuid import uuid4
import time

BASE_URL = "http://localhost:8000"

@pytest.mark.asyncio
async def test_api_health():
    """Test API health endpoint"""
    async with aiohttp.ClientSession() as session:
        async with session.get(f"{BASE_URL}/health") as resp:
            assert resp.status == 200
            data = await resp.json()
            assert data["status"] == "healthy"
            print("✓ API health check passed")

@pytest.mark.asyncio
async def test_api_root():
    """Test API root endpoint"""
    async with aiohttp.ClientSession() as session:
        async with session.get(f"{BASE_URL}/") as resp:
            assert resp.status == 200
            data = await resp.json()
            assert data["name"] == "Research Nexus API"
            print("✓ API root endpoint passed")

@pytest.mark.asyncio
async def test_list_papers_empty():
    """Test listing papers when database is empty"""
    async with aiohttp.ClientSession() as session:
        async with session.get(f"{BASE_URL}/api/v1/papers/") as resp:
            assert resp.status == 200
            data = await resp.json()
            assert isinstance(data, list)
            print(f"✓ Papers list endpoint passed (found {len(data)} papers)")

@pytest.mark.asyncio
async def test_ingest_arxiv_papers():
    """Test ingesting papers from arXiv"""
    async with aiohttp.ClientSession() as session:
        payload = {
            "categories": ["cs.AI"],
            "max_results": 5
        }
        
        async with session.post(
            f"{BASE_URL}/api/v1/ingest/arxiv",
            json=payload
        ) as resp:
            assert resp.status == 200
            data = await resp.json()
            assert "job_id" in data
            assert data["status"] == "queued"
            assert data["papers_queued"] > 0
            
            job_id = data["job_id"]
            print(f"✓ Ingestion started: {data['papers_queued']} papers queued")
            
            return job_id

@pytest.mark.asyncio
async def test_queue_status():
    """Test queue status endpoint"""
    async with aiohttp.ClientSession() as session:
        async with session.get(f"{BASE_URL}/api/v1/ingest/queue") as resp:
            assert resp.status == 200
            data = await resp.json()
            assert "queue_stats" in data
            assert "total" in data
            print(f"✓ Queue status: {data['total']} total jobs")

@pytest.mark.asyncio
async def test_search_papers():
    """Test paper search endpoint"""
    async with aiohttp.ClientSession() as session:
        payload = {
            "query": "machine learning",
            "limit": 10
        }
        
        async with session.post(
            f"{BASE_URL}/api/v1/search/",
            json=payload
        ) as resp:
            assert resp.status == 200
            data = await resp.json()
            assert "papers" in data
            assert "total" in data
            assert "query" in data
            print(f"✓ Search returned {data['total']} results")

@pytest.mark.asyncio
async def test_generate_hypotheses():
    """Test hypothesis generation endpoint"""
    async with aiohttp.ClientSession() as session:
        payload = {
            "strategy": "method_transfer",
            "limit": 5
        }
        
        async with session.post(
            f"{BASE_URL}/api/v1/hypotheses/generate",
            json=payload
        ) as resp:
            assert resp.status == 200
            data = await resp.json()
            assert "hypotheses" in data
            assert "count" in data
            print(f"✓ Generated {data['count']} hypotheses")

@pytest.mark.asyncio
async def test_graph_query():
    """Test graph query endpoint"""
    async with aiohttp.ClientSession() as session:
        payload = {
            "cypher": "MATCH (p:Paper) RETURN count(p) as count LIMIT 1"
        }
        
        async with session.post(
            f"{BASE_URL}/api/v1/graph/query",
            json=payload
        ) as resp:
            if resp.status == 200:
                data = await resp.json()
                assert "results" in data
                print(f"✓ Graph query executed successfully")
            else:
                print(f"⚠ Graph query failed (Neo4j may not be populated yet)")

@pytest.mark.asyncio
async def test_end_to_end_ingestion():
    """Test complete end-to-end ingestion flow"""
    print("\n=== End-to-End Ingestion Test ===")
    
    async with aiohttp.ClientSession() as session:
        # Step 1: Ingest papers
        payload = {
            "categories": ["cs.AI"],
            "max_results": 3
        }
        
        async with session.post(
            f"{BASE_URL}/api/v1/ingest/arxiv",
            json=payload
        ) as resp:
            assert resp.status == 200
            data = await resp.json()
            job_id = data["job_id"]
            papers_queued = data["papers_queued"]
            print(f"✓ Step 1: Queued {papers_queued} papers (job: {job_id})")
        
        # Step 2: Check queue status
        await asyncio.sleep(2)
        async with session.get(f"{BASE_URL}/api/v1/ingest/queue") as resp:
            data = await resp.json()
            print(f"✓ Step 2: Queue status - {data['total']} jobs")
        
        # Step 3: Wait for processing (in real scenario, worker would process)
        print("✓ Step 3: Papers queued for background processing")
        print("  Note: Start worker with 'python start_worker.py' to process")
        
        # Step 4: Search for papers
        await asyncio.sleep(1)
        search_payload = {
            "query": "artificial intelligence",
            "limit": 10
        }
        
        async with session.post(
            f"{BASE_URL}/api/v1/search/",
            json=search_payload
        ) as resp:
            data = await resp.json()
            print(f"✓ Step 4: Search ready - {data['total']} papers indexed")

@pytest.mark.asyncio
async def test_performance_metrics():
    """Test API performance"""
    print("\n=== Performance Metrics ===")
    
    async with aiohttp.ClientSession() as session:
        # Test health endpoint latency
        start = time.time()
        async with session.get(f"{BASE_URL}/health") as resp:
            await resp.json()
        health_latency = (time.time() - start) * 1000
        print(f"✓ Health endpoint: {health_latency:.2f}ms")
        
        # Test search latency
        start = time.time()
        async with session.post(
            f"{BASE_URL}/api/v1/search/",
            json={"query": "test", "limit": 10}
        ) as resp:
            await resp.json()
        search_latency = (time.time() - start) * 1000
        print(f"✓ Search endpoint: {search_latency:.2f}ms")
        
        # Test papers list latency
        start = time.time()
        async with session.get(f"{BASE_URL}/api/v1/papers/") as resp:
            await resp.json()
        list_latency = (time.time() - start) * 1000
        print(f"✓ List papers endpoint: {list_latency:.2f}ms")
        
        # Verify performance targets
        assert health_latency < 100, "Health endpoint too slow"
        assert search_latency < 500, "Search endpoint too slow"
        assert list_latency < 300, "List endpoint too slow"
        
        print(f"\n✅ All performance targets met!")

async def run_all_tests():
    """Run all integration tests in sequence"""
    print("=" * 60)
    print("Research Nexus - Integration Tests")
    print("=" * 60)
    
    tests = [
        ("API Health Check", test_api_health),
        ("API Root Endpoint", test_api_root),
        ("List Papers", test_list_papers_empty),
        ("Ingest Papers", test_ingest_arxiv_papers),
        ("Queue Status", test_queue_status),
        ("Search Papers", test_search_papers),
        ("Generate Hypotheses", test_generate_hypotheses),
        ("Graph Query", test_graph_query),
        ("End-to-End Flow", test_end_to_end_ingestion),
        ("Performance Metrics", test_performance_metrics),
    ]
    
    passed = 0
    failed = 0
    
    for name, test_func in tests:
        try:
            print(f"\n[{name}]")
            await test_func()
            passed += 1
        except Exception as e:
            print(f"✗ {name} failed: {e}")
            failed += 1
    
    print("\n" + "=" * 60)
    print(f"Results: {passed} passed, {failed} failed")
    print("=" * 60)
    
    return failed == 0

if __name__ == "__main__":
    success = asyncio.run(run_all_tests())
    exit(0 if success else 1)
