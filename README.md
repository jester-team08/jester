# Jester

AI-agent usability testing platform (Bilkent CTIS 411/412, Team 08).

This branch contains the **First Increment**: SRS-UC-05 Manage Persona Library, SRS-UC-07 Create
Test, SRS-UC-08 Select Personas, SRS-UC-09 Build Custom Persona, SRS-UC-10 Generate Random
Personas and SRS-UC-27 Manage Saved Tests (44 functional requirements). Start test performs only
the target URL check; no agent runs and nothing calls the Claude API in this increment.

## Requirements
Docker, Python 3.14 + [uv](https://docs.astral.sh/uv/), Node 24 + pnpm, GNU make
(Windows: use WSL2 with Ubuntu and run everything inside it).

## Start
```bash
cp .env.example .env      # optional: set CREDENTIAL_KEY (see the comment in the file)
make up
```
- Web: http://localhost:3000 (English by default, Türkçe in the left menu)
- API docs: http://localhost:8000/docs
- Test web server TS: http://localhost:4000 (`/ok` 200, `/missing` 404, `/error` 500, `/slow` after 35 s)
- MinIO console: http://localhost:9001

The API container runs the migrations and loads the demo data on its first start.

## Demo (DEMO_MODE=true)
- No login screen: the demo account (data set D1) is the current user.
- The **Demo** box in the left menu switches to the empty demo account (D0) and has
  **Reset demo data**, which reloads D0 and D1 in about a second. Acceptance tests start from a fresh D1.
- The workspace switcher under "Jester" chooses *Demo User's workspace* or *Demo team (team)*.

## Tests
```bash
make test               # backend unit + integration tests, frontend Vitest
make test-integration   # integration tests only, against the PostgreSQL of `make up`
make lint               # ruff, eslint, tsc
make e2e                # Playwright acceptance flows against the running app (Chromium, Firefox, WebKit)
```
- Backend tests: `backend/tests/unit/test_ut_*` (SDD-UT-*), `backend/tests/integration/test_it_*`
  (SDD-IT-*). Integration tests need `TEST_DATABASE_URL` (default
  `postgresql+psycopg://jester:jester@localhost:5432/jester_test`) and skip without a database.
  `-m "not slow"` skips the 30-second `/slow` case.
- Frontend: `frontend/lib/validation.test.ts` is SDD-UT-SET-30.
- End-to-end: `frontend/e2e/*.spec.ts` (SDD-ST-POR-01, SDD-ST-SET-01, SDD-ST-CON-01 and the acceptance
  flows). Install the browsers once with `pnpm exec playwright install --with-deps`.
  On staging: `E2E_BASE_URL=… E2E_API_URL=… E2E_TS_URL=… pnpm e2e`. `E2E_SLOW=1` adds the 30-second case.

## Development
```bash
cd backend && uv sync && uv run pytest
cd frontend && pnpm install && pnpm dev
make contract   # after API schema changes: contract/openapi.json + frontend/lib/api/schema.d.ts
```
Branch from `develop`, open the PR into `develop`. See `CLAUDE.md` for conventions and
`docs/api-contract.md` for the endpoints and error shapes.
