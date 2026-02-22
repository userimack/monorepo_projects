.PHONY: help build up down restart logs clean fetch-ai fetch-ml fetch-cv fetch-cs fetch-math fetch-all shell

help:
	@echo "ArXiv Research Tracker - Docker Commands"
	@echo "=========================================="
	@echo "make build       - Build Docker image"
	@echo "make up          - Start the application"
	@echo "make down        - Stop the application"
	@echo "make restart     - Restart the application"
	@echo "make logs        - View application logs"
	@echo "make clean       - Remove containers and images"
	@echo ""
	@echo "Quick Fetch Commands:"
	@echo "make fetch-ai    - Fetch latest AI papers"
	@echo "make fetch-ml    - Fetch latest ML papers"
	@echo "make fetch-cv    - Fetch latest CV papers"
	@echo ""
	@echo "Bulk Fetch Commands:"
	@echo "make fetch-cs    - Fetch ALL Computer Science papers"
	@echo "make fetch-math  - Fetch ALL Mathematics papers"
	@echo "make fetch-all   - Fetch from ALL categories (30-40 min)"
	@echo ""
	@echo "make shell       - Open shell in container"

build:
	docker-compose build

up:
	docker-compose up -d
	@echo "Dashboard available at http://localhost:8501"

down:
	docker-compose down

restart:
	docker-compose restart

logs:
	docker-compose logs -f

clean:
	docker-compose down -v
	docker rmi arxiv-research-tracker 2>/dev/null || true

fetch-ai:
	docker-compose exec arxiv-tracker python fetch_papers.py --topics cs.AI --days 1

fetch-ml:
	docker-compose exec arxiv-tracker python fetch_papers.py --topics cs.LG --days 1

fetch-cv:
	docker-compose exec arxiv-tracker python fetch_papers.py --topics cs.CV --days 1

fetch-cs:
	@echo "Fetching ALL Computer Science papers (38 categories)..."
	docker-compose exec arxiv-tracker python fetch_all_categories.py --domains "Computer Science"

fetch-math:
	@echo "Fetching ALL Mathematics papers (28 categories)..."
	docker-compose exec arxiv-tracker python fetch_all_categories.py --domains "Mathematics"

fetch-all:
	@echo "⚠️  This will fetch from ALL categories and may take 30-40 minutes!"
	@echo "Press Ctrl+C within 5 seconds to cancel..."
	@sleep 5
	docker-compose exec arxiv-tracker python fetch_all_categories.py --all

shell:
	docker-compose exec arxiv-tracker /bin/bash
