.PHONY: up down test test-backend test-frontend lint seed reset-demo contract deploy

up:            ## Start everything (db, minio, api, web, test-server)
	docker compose up -d --build
	@echo "web http://localhost:3000  api http://localhost:8000/docs  test-server http://localhost:4000  minio http://localhost:9001"

down:
	docker compose down

test: test-backend test-frontend

test-backend:
	cd backend && uv run pytest

test-frontend:
	cd frontend && pnpm test

lint:
	cd backend && uv run ruff check . && uv run ruff format --check .
	cd frontend && pnpm lint && pnpm typecheck

seed:          ## Load demo data D0/D1 (F2a adds backend/scripts/seed.py)
	docker compose exec api uv run python -m scripts.seed

reset-demo:    ## Drop the database volume and reseed
	docker compose down -v
	$(MAKE) up
	$(MAKE) seed

contract:      ## OpenAPI from FastAPI -> contract/openapi.json -> frontend/lib/api/schema.d.ts
	cd backend && uv run python scripts/export_openapi.py
	cd frontend && pnpm contract

deploy:        ## Staging deploy (filled in by the AWS staging task)
	@echo "deploy: not configured yet (see AWS staging task)" && exit 1
