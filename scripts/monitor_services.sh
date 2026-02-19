#!/bin/bash

echo "=========================================="
echo "Research Nexus - Service Monitor"
echo "=========================================="
echo ""

# Check Docker services
echo "📦 Docker Services Status:"
docker-compose ps

echo ""
echo "🏥 Health Checks:"

# PostgreSQL
if curl -s http://localhost:5432 > /dev/null 2>&1 || nc -z localhost 5432 2>/dev/null; then
    echo "✅ PostgreSQL: Running (port 5432)"
else
    echo "❌ PostgreSQL: Not accessible"
fi

# Neo4j
if curl -s http://localhost:7474 > /dev/null 2>&1; then
    echo "✅ Neo4j: Running (port 7474)"
else
    echo "❌ Neo4j: Not accessible"
fi

# Elasticsearch
if curl -s http://localhost:9200/_cluster/health > /dev/null 2>&1; then
    echo "✅ Elasticsearch: Running (port 9200)"
else
    echo "❌ Elasticsearch: Not accessible"
fi

# Qdrant
if curl -s http://localhost:6333/health > /dev/null 2>&1; then
    echo "✅ Qdrant: Running (port 6333)"
else
    echo "⚠️  Qdrant: Port open but health check may fail"
fi

# MinIO
if curl -s http://localhost:9002/minio/health/live > /dev/null 2>&1; then
    echo "✅ MinIO: Running (ports 9002, 9003)"
else
    echo "❌ MinIO: Not accessible"
fi

# Redis
if redis-cli -h localhost -p 6379 ping > /dev/null 2>&1 || nc -z localhost 6379 2>/dev/null; then
    echo "✅ Redis: Running (port 6379)"
else
    echo "❌ Redis: Not accessible"
fi

# API
if curl -s http://localhost:8000/health | grep -q "healthy"; then
    echo "✅ API: Running (port 8000)"
else
    echo "❌ API: Not accessible"
fi

echo ""
echo "📊 Resource Usage:"
docker stats --no-stream --format "table {{.Name}}\t{{.CPUPerc}}\t{{.MemUsage}}" | head -8

echo ""
echo "🔗 Quick Links:"
echo "  - API Docs: http://localhost:8000/docs"
echo "  - Neo4j Browser: http://localhost:7474"
echo "  - MinIO Console: http://localhost:9003"
echo "  - Elasticsearch: http://localhost:9200"
echo ""
