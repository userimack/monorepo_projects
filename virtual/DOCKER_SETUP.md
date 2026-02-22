# 🐳 TradeMock India - Docker Setup

## Running the Application with Docker

This guide will help you run the entire TradeMock India application using Docker containers.

---

## 📋 Prerequisites

- Docker Desktop installed (includes Docker Compose)
- At least 4GB RAM available for Docker
- Ports 3000, 3001, 5432, and 6379 available

---

## 🚀 Quick Start

### 1. Build and Start All Services

```bash
# From the project root directory
docker-compose up --build
```

This will:
- Build the backend API container
- Build the frontend web container
- Start PostgreSQL with TimescaleDB
- Start Redis
- Run database migrations
- Start all services

### 2. Access the Application

- **Frontend**: http://localhost:3000
- **Backend API**: http://localhost:3001
- **API Health**: http://localhost:3001/health

### 3. Login

Use any of the test accounts:
- Email: `free@test.com`
- Password: `Test@1234`

---

## 🛠️ Docker Commands

### Start Services (Detached Mode)
```bash
docker-compose up -d
```

### Stop Services
```bash
docker-compose down
```

### Stop and Remove Volumes (Clean Slate)
```bash
docker-compose down -v
```

### View Logs
```bash
# All services
docker-compose logs -f

# Specific service
docker-compose logs -f api
docker-compose logs -f web
docker-compose logs -f postgres
docker-compose logs -f redis
```

### Rebuild Containers
```bash
# Rebuild all
docker-compose up --build

# Rebuild specific service
docker-compose up --build api
```

### Check Service Status
```bash
docker-compose ps
```

---

## 🗄️ Database Management

### Run Migrations
```bash
docker-compose exec api npx prisma migrate deploy
```

### Seed Database
```bash
docker-compose exec api npx prisma db seed
```

### Access PostgreSQL
```bash
docker-compose exec postgres psql -U trademock -d trademock
```

### Prisma Studio (Database GUI)
```bash
docker-compose exec api npx prisma studio
```

---

## 🔧 Troubleshooting

### Port Already in Use

If you get port conflicts:

```bash
# Check what's using the port
lsof -i :3000  # or :3001, :5432, :6379

# Kill the process or change ports in docker-compose.yml
```

### Database Connection Issues

```bash
# Check if postgres is healthy
docker-compose ps postgres

# View postgres logs
docker-compose logs postgres

# Restart postgres
docker-compose restart postgres
```

### API Not Starting

```bash
# Check API logs
docker-compose logs api

# Rebuild API container
docker-compose up --build api

# Check if migrations ran
docker-compose exec api npx prisma migrate status
```

### Frontend Not Loading

```bash
# Check web logs
docker-compose logs web

# Verify API is accessible
curl http://localhost:3001/health

# Rebuild web container
docker-compose up --build web
```

---

## 🔐 Environment Variables

### Backend (API)

The following environment variables are set in `docker-compose.yml`:

```yaml
DATABASE_URL: postgresql://trademock:trademock123@postgres:5432/trademock
REDIS_URL: redis://redis:6379
JWT_SECRET: your-super-secret-jwt-key-change-in-production
JWT_REFRESH_SECRET: your-super-secret-refresh-key-change-in-production
PORT: 3001
NODE_ENV: production
```

⚠️ **Important**: Change the JWT secrets for production!

### Frontend (Web)

```yaml
NEXT_PUBLIC_API_URL: http://localhost:3001
```

---

## 📦 Services Overview

### PostgreSQL (TimescaleDB)
- **Image**: `timescale/timescaledb:latest-pg16`
- **Port**: 5432
- **Database**: trademock
- **User**: trademock
- **Password**: trademock123

### Redis
- **Image**: `redis:7-alpine`
- **Port**: 6379
- **Persistence**: Enabled with volume

### Backend API
- **Build**: Custom Dockerfile
- **Port**: 3001
- **Framework**: Fastify
- **Features**: REST API + WebSocket

### Frontend Web
- **Build**: Custom Dockerfile
- **Port**: 3000
- **Framework**: Next.js 14

---

## 🔄 Development vs Production

### Development Mode (Current Setup)

```bash
# Start with hot reload (not containerized)
cd apps/api && pnpm dev
cd apps/web && pnpm dev
```

### Production Mode (Docker)

```bash
# Start all services in containers
docker-compose up -d
```

---

## 📊 Resource Usage

Typical resource usage:
- **PostgreSQL**: ~100-200 MB RAM
- **Redis**: ~10-20 MB RAM
- **API**: ~150-300 MB RAM
- **Web**: ~100-200 MB RAM
- **Total**: ~400-700 MB RAM

---

## 🧹 Cleanup

### Remove All Containers and Volumes
```bash
docker-compose down -v
```

### Remove Images
```bash
docker rmi trademock-api trademock-web
```

### Full Cleanup
```bash
# Stop and remove everything
docker-compose down -v

# Remove images
docker rmi $(docker images | grep trademock | awk '{print $3}')

# Prune unused Docker resources
docker system prune -a
```

---

## 🚀 Production Deployment

For production deployment, consider:

1. **Change JWT Secrets**: Update in docker-compose.yml or use environment files
2. **Use External Database**: Point DATABASE_URL to managed PostgreSQL
3. **Enable HTTPS**: Add nginx reverse proxy
4. **Set Resource Limits**: Add memory/CPU limits to docker-compose.yml
5. **Enable Logging**: Configure log aggregation
6. **Add Monitoring**: Prometheus + Grafana
7. **Backup Strategy**: Regular database backups
8. **Use Docker Swarm or Kubernetes**: For orchestration

---

## 📝 Example Production docker-compose.yml

```yaml
services:
  api:
    image: trademock-api:latest
    deploy:
      replicas: 2
      resources:
        limits:
          cpus: '1'
          memory: 512M
    environment:
      DATABASE_URL: ${DATABASE_URL}
      REDIS_URL: ${REDIS_URL}
      JWT_SECRET: ${JWT_SECRET}
      JWT_REFRESH_SECRET: ${JWT_REFRESH_SECRET}
    restart: always
```

---

## ✅ Verification Checklist

After starting with Docker:

- [ ] All containers are running: `docker-compose ps`
- [ ] API health check passes: `curl http://localhost:3001/health`
- [ ] Frontend loads: Open http://localhost:3000
- [ ] Can login with test account
- [ ] Dashboard shows data
- [ ] WebSocket connection works
- [ ] Database has seed data

---

## 🆘 Getting Help

If you encounter issues:

1. Check logs: `docker-compose logs -f`
2. Verify all services are healthy: `docker-compose ps`
3. Restart services: `docker-compose restart`
4. Rebuild from scratch: `docker-compose down -v && docker-compose up --build`

---

## 🎉 Success!

Once all services are running, you have a fully containerized TradeMock India application ready for development or deployment!

**Happy Trading! 📈**
