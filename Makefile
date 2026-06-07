.PHONY: help dev docker-up docker-down test lint

help:
	@echo "ResearchOS — Available commands:"
	@echo "  make dev          Start local dev (requires Docker for services)"
	@echo "  make docker-up    Start full Docker stack"
	@echo "  make docker-down  Stop Docker stack"
	@echo "  make test         Run all tests"
	@echo "  make lint         Lint backend code"
	@echo "  make db-shell     Open PostgreSQL shell"
	@echo "  make redis-cli    Open Redis CLI"

dev:
	@echo "Starting supporting services..."
	docker-compose up -d db redis chromadb
	@echo "Starting backend..."
	cd backend && uvicorn app.main:app --reload --port 8000 &
	@echo "Starting Celery worker..."
	cd backend && celery -A app.workers.celery_app worker --loglevel=info -Q research &
	@echo "Starting frontend..."
	cd frontend && npm run dev

docker-up:
	docker-compose up -d
	@echo "✓ Stack started"
	@echo "  Frontend:   http://localhost:3000"
	@echo "  API:        http://localhost:8000"
	@echo "  API Docs:   http://localhost:8000/api/docs"
	@echo "  Flower:     http://localhost:5555"

docker-down:
	docker-compose down

test-backend:
	cd backend && pytest tests/ -v

test-frontend:
	cd frontend && npm test -- --run

test: test-backend test-frontend

lint:
	cd backend && python -m flake8 app/ --max-line-length=110
	cd frontend && npx eslint src/ --ext ts,tsx

db-shell:
	docker-compose exec db psql -U postgres -d research_db

redis-cli:
	docker-compose exec redis redis-cli

install:
	cd backend && pip install -r requirements.txt
	cd frontend && npm install

setup: install
	cp backend/.env.example backend/.env
	@echo "✓ Setup complete. Edit backend/.env with your API keys."
