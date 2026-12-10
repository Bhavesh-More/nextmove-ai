# API + worker image. Build context: apps/api
FROM python:3.12-slim AS base
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 UV_COMPILE_BYTECODE=1
RUN pip install --no-cache-dir uv
WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project
COPY . .
RUN uv sync --frozen --no-dev
# Never bake secrets into the image: pass DATABASE_URL, REDIS_URL, GROQ_API_KEY, ... at runtime.
ENV APP_ENV=production DEMO_AUTH_ENABLED=false
EXPOSE 8010
CMD ["uv", "run", "uvicorn", "app.main:app_factory", "--factory", "--host", "0.0.0.0", "--port", "8010"]
