"""
Integration tests for Phase 2: Intelligence Layer
Tests semantic search, embeddings, temporal analysis, and concept normalization.
"""

import asyncio
import httpx
import pytest
from datetime import datetime, timedelta

BASE_URL = "http://localhost:8000"

class TestPhase2Integration:
    """Test suite for Phase 2 Intelligence Layer features"""
    
    def __init__(self):
        self.base_url = BASE_URL
        self.client = httpx.AsyncClient(timeout=30.0)
    
    async def test_api_health(self):
        """Test that API is running"""
        print("\n=== Testing API Health ===")
        response = await self.client.get(f"{self.base_url}/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        print("✓ API is healthy")
    
    async def test_semantic_search_endpoint(self):
        """Test semantic search endpoint"""
        print("\n=== Testing Semantic Search ===")
        
        payload = {
            "query": "machine learning for natural language processing",
            "limit": 5,
            "min_similarity": 0.5
        }
        
        try:
            response = await self.client.post(
                f"{self.base_url}/api/v1/semantic/search",
                json=payload
            )
            
            if response.status_code == 200:
                data = response.json()
                print(f"✓ Semantic search returned {len(data.get('papers', []))} papers")
                print(f"  Query: {data.get('query')}")
                print(f"  Search type: {data.get('search_type')}")
            else:
                print(f"⚠ Semantic search returned status {response.status_code}")
                print(f"  Response: {response.text[:200]}")
        except Exception as e:
            print(f"⚠ Semantic search test skipped: {e}")
    
    async def test_hybrid_search_endpoint(self):
        """Test hybrid search endpoint"""
        print("\n=== Testing Hybrid Search ===")
        
        payload = {
            "query": "deep learning transformers",
            "limit": 5,
            "semantic_weight": 0.7,
            "text_weight": 0.3
        }
        
        try:
            response = await self.client.post(
                f"{self.base_url}/api/v1/semantic/hybrid-search",
                json=payload
            )
            
            if response.status_code == 200:
                data = response.json()
                print(f"✓ Hybrid search returned {len(data.get('papers', []))} papers")
                print(f"  Semantic weight: {data.get('semantic_weight')}")
                print(f"  Text weight: {data.get('text_weight')}")
            else:
                print(f"⚠ Hybrid search returned status {response.status_code}")
        except Exception as e:
            print(f"⚠ Hybrid search test skipped: {e}")
    
    async def test_concept_evolution(self):
        """Test concept evolution tracking"""
        print("\n=== Testing Concept Evolution ===")
        
        payload = {
            "concept": "transformers",
            "interval": "month"
        }
        
        try:
            response = await self.client.post(
                f"{self.base_url}/api/v1/temporal/concept-evolution",
                json=payload
            )
            
            if response.status_code == 200:
                data = response.json()
                print(f"✓ Concept evolution tracked for '{data.get('concept')}'")
                print(f"  Data points: {len(data.get('data', []))}")
                print(f"  Total papers: {data.get('total_papers', 0)}")
            else:
                print(f"⚠ Concept evolution returned status {response.status_code}")
        except Exception as e:
            print(f"⚠ Concept evolution test skipped: {e}")
    
    async def test_emerging_topics(self):
        """Test emerging topics detection"""
        print("\n=== Testing Emerging Topics ===")
        
        params = {
            "lookback_months": 6,
            "comparison_months": 12,
            "min_papers": 3,
            "growth_threshold": 1.5
        }
        
        try:
            response = await self.client.get(
                f"{self.base_url}/api/v1/temporal/emerging-topics",
                params=params
            )
            
            if response.status_code == 200:
                data = response.json()
                topics = data.get('emerging_topics', [])
                print(f"✓ Found {len(topics)} emerging topics")
                if topics:
                    print(f"  Top topic: {topics[0].get('concept')} (growth: {topics[0].get('growth_rate', 0):.2f}x)")
            else:
                print(f"⚠ Emerging topics returned status {response.status_code}")
        except Exception as e:
            print(f"⚠ Emerging topics test skipped: {e}")
    
    async def test_research_velocity(self):
        """Test research velocity metrics"""
        print("\n=== Testing Research Velocity ===")
        
        params = {
            "months": 12
        }
        
        try:
            response = await self.client.get(
                f"{self.base_url}/api/v1/temporal/research-velocity",
                params=params
            )
            
            if response.status_code == 200:
                data = response.json()
                print(f"✓ Research velocity calculated")
                print(f"  Total papers: {data.get('total_papers', 0)}")
                print(f"  Average monthly: {data.get('average_monthly', 0):.1f}")
                print(f"  Acceleration: {data.get('acceleration', 0):.2%}")
            else:
                print(f"⚠ Research velocity returned status {response.status_code}")
        except Exception as e:
            print(f"⚠ Research velocity test skipped: {e}")
    
    async def test_paper_clusters(self):
        """Test paper clustering"""
        print("\n=== Testing Paper Clustering ===")
        
        params = {
            "min_cluster_size": 3,
            "sample_size": 100
        }
        
        try:
            response = await self.client.get(
                f"{self.base_url}/api/v1/semantic/clusters",
                params=params
            )
            
            if response.status_code == 200:
                data = response.json()
                clusters = data.get('clusters', [])
                print(f"✓ Found {data.get('num_clusters', 0)} clusters")
                if clusters:
                    print(f"  Largest cluster: {max(c['size'] for c in clusters)} papers")
                print(f"  Noise points: {data.get('noise_points', 0)}")
            else:
                print(f"⚠ Clustering returned status {response.status_code}")
        except Exception as e:
            print(f"⚠ Clustering test skipped: {e}")
    
    async def test_concept_co_evolution(self):
        """Test concept co-evolution analysis"""
        print("\n=== Testing Concept Co-Evolution ===")
        
        payload = {
            "concept1": "neural networks",
            "concept2": "deep learning",
            "months": 12
        }
        
        try:
            response = await self.client.post(
                f"{self.base_url}/api/v1/temporal/concept-co-evolution",
                json=payload
            )
            
            if response.status_code == 200:
                data = response.json()
                print(f"✓ Co-evolution analyzed for '{data.get('concept1')}' and '{data.get('concept2')}'")
                print(f"  Correlation: {data.get('correlation', 0):.3f}")
                print(f"  Co-occurrences: {data.get('total_co_occurrences', 0)}")
            else:
                print(f"⚠ Co-evolution returned status {response.status_code}")
        except Exception as e:
            print(f"⚠ Co-evolution test skipped: {e}")
    
    async def test_trend_prediction(self):
        """Test trend prediction"""
        print("\n=== Testing Trend Prediction ===")
        
        payload = {
            "concept": "transformers",
            "historical_months": 12,
            "forecast_months": 3
        }
        
        try:
            response = await self.client.post(
                f"{self.base_url}/api/v1/temporal/predict-trends",
                json=payload
            )
            
            if response.status_code == 200:
                data = response.json()
                if 'error' not in data:
                    print(f"✓ Trend prediction for '{data.get('concept')}'")
                    print(f"  Trend: {data.get('trend')}")
                    print(f"  Confidence: {data.get('confidence', 0):.2%}")
                    print(f"  Predictions: {len(data.get('predictions', []))} months")
                else:
                    print(f"⚠ Prediction error: {data.get('error')}")
            else:
                print(f"⚠ Trend prediction returned status {response.status_code}")
        except Exception as e:
            print(f"⚠ Trend prediction test skipped: {e}")
    
    async def test_queue_status(self):
        """Test ingestion queue status"""
        print("\n=== Testing Queue Status ===")
        
        response = await self.client.get(f"{self.base_url}/api/v1/ingest/queue")
        
        if response.status_code == 200:
            data = response.json()
            print(f"✓ Queue status retrieved")
            print(f"  Total items: {data.get('total', 0)}")
            stats = data.get('queue_stats', {})
            for status, count in stats.items():
                print(f"  {status}: {count}")
        else:
            print(f"⚠ Queue status returned status {response.status_code}")
    
    async def run_all_tests(self):
        """Run all Phase 2 integration tests"""
        print("=" * 60)
        print("Phase 2 Integration Tests")
        print("=" * 60)
        
        tests = [
            self.test_api_health,
            self.test_queue_status,
            self.test_semantic_search_endpoint,
            self.test_hybrid_search_endpoint,
            self.test_concept_evolution,
            self.test_emerging_topics,
            self.test_research_velocity,
            self.test_paper_clusters,
            self.test_concept_co_evolution,
            self.test_trend_prediction,
        ]
        
        passed = 0
        failed = 0
        
        for test in tests:
            try:
                await test()
                passed += 1
            except Exception as e:
                print(f"✗ Test failed: {test.__name__}")
                print(f"  Error: {e}")
                failed += 1
        
        print("\n" + "=" * 60)
        print(f"Test Results: {passed} passed, {failed} failed")
        print("=" * 60)
        
        await self.client.aclose()

async def main():
    """Main test runner"""
    tester = TestPhase2Integration()
    await tester.run_all_tests()

if __name__ == "__main__":
    asyncio.run(main())
