.PHONY: up down test test-backend test-frontend test-integration lint seed reset-demo migrate contract deploy e2e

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

seed:          ## Reload demo data D0/D1 (also: Demo menu > Reset demo data)
	docker compose exec api uv run --no-dev python -m app.seed.demo

reset-demo:    ## Drop the database volume and start again with fresh demo data
	docker compose down -v
	$(MAKE) up

migrate:       ## Apply database migrations
	docker compose exec api uv run --no-dev alembic upgrade head

test-integration: ## Integration tests against the local PostgreSQL of `make up`
	-docker compose exec db createdb -U jester jester_test 2>/dev/null
	cd backend && TEST_DATABASE_URL=postgresql+psycopg://jester:jester@localhost:5432/jester_test \
		uv run pytest tests/integration

e2e:           ## Playwright end-to-end suite against the running app (make up)
	cd frontend && pnpm e2e

contract:      ## OpenAPI from FastAPI -> contract/openapi.json -> frontend/lib/api/schema.d.ts
	cd backend && uv run python scripts/export_openapi.py
	cd frontend && pnpm contract

deploy:        ## Staging deploy (filled in by the AWS staging task)
	@echo "deploy: not configured yet (see AWS staging task)" && exit 1
