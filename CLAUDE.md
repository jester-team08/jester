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

## First Increment scope
SRS-UC-05, 07, 08, 09, 10, 27 (44 FRs). Nothing runs an agent and nothing calls the Claude API.
Start test performs only the target URL check (SRS-FR-SET-08, SET-09).

## Architecture rules (SDD Sections 1.1 and 3.3)
- Web client -> controller (`app/api`) -> service (`app/services`) -> domain (`app/domain`) ->
  repository (`app/repositories`) -> PostgreSQL / object storage (`app/infra`).
- Domain classes import nothing from FastAPI or SQLAlchemy. Class and operation names are those
  of SDD Figures 18-20 in snake_case (`generateRandom` -> `generate_random`). Never rename a class.
- Every request resolves the user and workspace through `WorkspaceService`; a foreign or unknown
  id answers 404 (SRS-NFR-SEC-03).
- `validate()` returns every invalid field at once; errors use the shapes in `docs/api-contract.md`.
- Limits live only in `backend/app/domain/limits.py` and `frontend/lib/limits.ts`.
- The database has only the 13 tables of SDD Tables 2-5 and 8-16 (migration `0001`).
- Every visible text is in `frontend/messages/en` and `frontend/messages/tr`. No hard-coded strings.
- Every input uses `FormField` (label, helper or example, counter, error) (SRS-NFR-USA-02).
- Test file names carry the SDD ids, e.g. `test_ut_set_01_persona_validate_bva.py`.
- Never write secrets into code, tests, prompts or logs. Never print a credential; mask it.
