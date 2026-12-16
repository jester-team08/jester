# Jester

AI-agent usability testing platform.

## Requirements
Docker, Python 3.14 + [uv](https://docs.astral.sh/uv/), Node 24 + pnpm, GNU make
(Windows: `choco install make` or `winget install GnuWin32.Make`, or use Git Bash / WSL).

## Start
```bash
cp .env.example .env
make up
```
- Web: http://localhost:3000
- API docs: http://localhost:8000/docs
- Test server: http://localhost:4000
- MinIO console: http://localhost:9001

## Development
```bash
cd backend && uv sync && uv run pytest
cd frontend && pnpm install && pnpm dev
make contract   # after API schema changes
```
Branch from `develop`, open the PR into `develop`. See `CLAUDE.md` for conventions.
