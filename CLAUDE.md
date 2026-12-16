# Jester

AI-agent usability testing platform (Bilkent CTIS 411/412, team 08).

## Layout
- `backend/` FastAPI, Python 3.14, uv. Entry `app/main.py`. Tests in `backend/tests` (pytest).
- `frontend/` Next.js (App Router), Node 24, pnpm. API types in `lib/api/schema.d.ts` (generated, do not edit).
- `test-server/` small target website personas test against (Node 24, no dependencies).
- `contract/openapi.json` generated from FastAPI by `make contract`.

## Commands
- `make up` start db, minio, api (:8000), web (:3000), test-server (:4000)
- `make test`, `make lint`, `make contract`, `make seed`, `make reset-demo`

## Rules
- Branch from `develop`; PR into `develop`; 1 approval + green CI. Never push to `main`.
- After changing Pydantic schemas or routes run `make contract` and commit both generated files.
- JSON is camelCase on the wire.
- Do not commit `.env`, credentials or real user data.
- Fill the GenAI line in every PR.
