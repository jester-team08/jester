FROM python:3.14-slim
COPY --from=ghcr.io/astral-sh/uv:0.9 /uv /usr/local/bin/uv
WORKDIR /app
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project
COPY . .
EXPOSE 8000
# Migrate, load the demo data once, then serve
CMD ["sh", "-c", "uv run --no-dev alembic upgrade head && uv run --no-dev python -m app.seed.demo --if-empty && exec uv run --no-dev uvicorn app.main:app --host 0.0.0.0 --port 8000"]
