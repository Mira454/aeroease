FROM ghcr.io/astral-sh/uv:latest AS uv
FROM python:3.12-slim

COPY --from=uv /uv /usr/local/bin/uv
WORKDIR /app

COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project

COPY api/ ./api/
COPY models/baseline_pipeline.joblib ./models/baseline_pipeline.joblib

ENV PATH="/app/.venv/bin:$PATH"
CMD ["sh", "-c", "exec uvicorn api.fast:app --host 0.0.0.0 --port ${PORT:-8080}"]
