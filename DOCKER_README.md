# Docker Deployment Guide

Complete guide for running the ArXiv Research Tracker in Docker with best practices.

## 🐳 Quick Start

### Using Docker Compose (Recommended)

```bash
# Build and start the application
docker-compose up -d

# View logs
docker-compose logs -f

# Stop the application
docker-compose down
```

The dashboard will be available at **http://localhost:8501**

### Using Makefile (Easiest)

```bash
# Start everything
make up

# View logs
make logs

# Fetch some papers
make fetch-ai

# Stop everything
make down
```

## 📋 Prerequisites

- Docker Engine 20.10+
- Docker Compose 2.0+
- 2GB free disk space
- Port 8501 available

## 🏗️ Architecture

### Multi-Stage Build
- **Stage 1 (Builder)**: Compiles dependencies
- **Stage 2 (Runtime)**: Minimal production image

### Security Features
- Non-root user (appuser)
- Read-only filesystem where possible
- Minimal attack surface
- No unnecessary packages

### Performance Optimizations
- Layer caching for dependencies
- Slim base image (python:3.11-slim)
- .dockerignore for faster builds
- Volume mounts for data persistence

## 🚀 Deployment Options

### Option 1: Docker Compose (Development)

```bash
# Start with live code reload
docker-compose up

# Start in background
docker-compose up -d

# Rebuild after code changes
docker-compose up --build
```

### Option 2: Docker Run (Production)

```bash
# Build image
docker build -t arxiv-tracker:latest .

# Run container
docker run -d \
  --name arxiv-tracker \
  -p 8501:8501 \
  -v $(pwd)/data:/app/data \
  --restart unless-stopped \
  arxiv-tracker:latest
```

### Option 3: Makefile Commands

```bash
make help          # Show all commands
make build         # Build image
make up            # Start application
make down          # Stop application
make restart       # Restart application
make logs          # View logs
make clean         # Remove everything
make fetch-ai      # Fetch AI papers
make fetch-ml      # Fetch ML papers
make fetch-cv      # Fetch CV papers
make shell         # Open container shell
```

## 📊 Data Persistence

Data is persisted using Docker volumes:

```yaml
volumes:
  - ./data:/app/data  # Papers database
```

This ensures your papers survive container restarts.

## 🔧 Configuration

### Environment Variables

Edit `docker-compose.yml` to customize:

```yaml
environment:
  - STREAMLIT_SERVER_PORT=8501
  - STREAMLIT_SERVER_ADDRESS=0.0.0.0
  - STREAMLIT_SERVER_HEADLESS=true
  - STREAMLIT_BROWSER_GATHER_USAGE_STATS=false
```

### Streamlit Configuration

The Dockerfile creates `.streamlit/config.toml` with:
- Headless mode enabled
- CORS disabled for security
- Custom theme colors
- Usage stats disabled

## 🏥 Health Checks

The container includes health checks:

```dockerfile
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:8501/_stcore/health || exit 1
```

Check health status:
```bash
docker ps
docker inspect arxiv-tracker | grep Health
```

## 📝 Logs

### View Logs
```bash
# Follow logs
docker-compose logs -f

# Last 100 lines
docker-compose logs --tail=100

# Specific service
docker-compose logs arxiv-tracker
```

### Log Rotation
Configure in `docker-compose.yml`:

```yaml
logging:
  driver: "json-file"
  options:
    max-size: "10m"
    max-file: "3"
```

## 🔄 Updates and Maintenance

### Update Application

```bash
# Pull latest code
git pull

# Rebuild and restart
docker-compose up --build -d
```

### Clean Up

```bash
# Remove containers and volumes
make clean

# Or manually
docker-compose down -v
docker system prune -a
```

## 🐛 Troubleshooting

### Container Won't Start

```bash
# Check logs
docker-compose logs

# Check if port is in use
lsof -i :8501

# Restart Docker daemon
sudo systemctl restart docker
```

### Permission Issues

```bash
# Fix data directory permissions
sudo chown -R $USER:$USER ./data

# Or run as root (not recommended)
docker-compose run --user root arxiv-tracker bash
```

### Out of Memory

```bash
# Increase Docker memory limit
# Docker Desktop: Settings > Resources > Memory

# Or limit container memory
docker-compose run -m 2g arxiv-tracker
```

### Network Issues

```bash
# Recreate network
docker-compose down
docker network prune
docker-compose up
```

## 🔐 Security Best Practices

### Implemented
✅ Non-root user
✅ Minimal base image
✅ No unnecessary packages
✅ Health checks
✅ Read-only where possible
✅ XSRF protection enabled

### Additional Recommendations
- Use secrets for sensitive data
- Enable TLS/SSL for production
- Implement rate limiting
- Regular security updates
- Network isolation

## 🌐 Production Deployment

### Using Reverse Proxy (Nginx)

```nginx
server {
    listen 80;
    server_name arxiv-tracker.example.com;

    location / {
        proxy_pass http://localhost:8501;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

### Using Docker Swarm

```bash
# Initialize swarm
docker swarm init

# Deploy stack
docker stack deploy -c docker-compose.yml arxiv

# Scale service
docker service scale arxiv_arxiv-tracker=3
```

### Using Kubernetes

```bash
# Create deployment
kubectl create deployment arxiv-tracker \
  --image=arxiv-tracker:latest \
  --port=8501

# Expose service
kubectl expose deployment arxiv-tracker \
  --type=LoadBalancer \
  --port=80 \
  --target-port=8501
```

## 📈 Monitoring

### Container Stats

```bash
# Real-time stats
docker stats arxiv-tracker

# Resource usage
docker-compose top
```

### Application Metrics

Access Streamlit metrics at:
- Health: `http://localhost:8501/_stcore/health`
- Metrics: `http://localhost:8501/_stcore/metrics`

## 🔄 Backup and Restore

### Backup Data

```bash
# Backup papers database
docker cp arxiv-tracker:/app/data/papers.json ./backup/

# Or use volume backup
docker run --rm \
  -v arxiv-data:/data \
  -v $(pwd)/backup:/backup \
  alpine tar czf /backup/arxiv-data.tar.gz /data
```

### Restore Data

```bash
# Restore from backup
docker cp ./backup/papers.json arxiv-tracker:/app/data/

# Or restore volume
docker run --rm \
  -v arxiv-data:/data \
  -v $(pwd)/backup:/backup \
  alpine tar xzf /backup/arxiv-data.tar.gz -C /
```

## 🎯 Performance Tuning

### Optimize Build Time

```bash
# Use BuildKit
DOCKER_BUILDKIT=1 docker-compose build

# Cache dependencies
docker-compose build --no-cache
```

### Optimize Runtime

```yaml
# In docker-compose.yml
deploy:
  resources:
    limits:
      cpus: '2'
      memory: 2G
    reservations:
      cpus: '1'
      memory: 1G
```

## 📚 Additional Resources

- [Docker Best Practices](https://docs.docker.com/develop/dev-best-practices/)
- [Streamlit Deployment](https://docs.streamlit.io/knowledge-base/tutorials/deploy)
- [Docker Security](https://docs.docker.com/engine/security/)

## 🆘 Support

If you encounter issues:
1. Check logs: `make logs`
2. Verify health: `docker ps`
3. Review configuration
4. Consult documentation
5. Open an issue on GitHub

---

**Happy Dockerizing! 🐳📚**
