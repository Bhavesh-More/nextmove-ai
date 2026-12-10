#!/usr/bin/env bash
# Full-stack browser verification: Postgres+Redis (docker), API, Celery worker, built Next.js app, Playwright.
# The Groq key is deliberately blanked so the run never spends LLM credits.
set -euo pipefail
cd "$(dirname "$0")/.."
ROOT=$(pwd)
API_PORT=${API_PORT:-8010}
WEB_PORT=${WEB_PORT:-3010}
PIDS=()
cleanup() {
  for p in "${PIDS[@]:-}"; do kill "$p" 2>/dev/null || true; done
  # `uv run` / `pnpm` spawn children that outlive the wrapper: stop whatever still holds our ports/worker.
  for port in "$API_PORT" "$WEB_PORT"; do lsof -ti "tcp:$port" 2>/dev/null | xargs kill 2>/dev/null || true; done
  pkill -f "celery -A app.workers.celery_app" 2>/dev/null || true
}
cleanup 2>/dev/null || true   # clear leftovers from an interrupted earlier run
trap cleanup EXIT

docker compose up -d --wait >/dev/null
( cd apps/api && uv run alembic upgrade head >/dev/null )
( cd apps/api && PYTHONPATH=. GROQ_API_KEY="" GROQ_API_KEYS="" uv run python -c "from app.workers.tasks import ingest_demo_jobs; print(ingest_demo_jobs())" )

( cd apps/api && GROQ_API_KEY="" GROQ_API_KEYS="" CORS_ORIGINS="http://localhost:$WEB_PORT" uv run uvicorn app.main:app_factory --factory --port "$API_PORT" >"$ROOT/.e2e-api.log" 2>&1 ) &
PIDS+=($!)
( cd apps/api && GROQ_API_KEY="" GROQ_API_KEYS="" uv run celery -A app.workers.celery_app worker -l warning >"$ROOT/.e2e-worker.log" 2>&1 ) &
PIDS+=($!)
( cd apps/web && NEXT_PUBLIC_API_URL="http://localhost:$API_PORT" NEXT_PUBLIC_DEMO_AUTH=true pnpm build >"$ROOT/.e2e-build.log" 2>&1 && pnpm exec next start -p "$WEB_PORT" >"$ROOT/.e2e-web.log" 2>&1 ) &
PIDS+=($!)

for url in "http://localhost:$API_PORT/health/ready" "http://localhost:$WEB_PORT/"; do
  for _ in $(seq 1 120); do curl -sf "$url" >/dev/null && break; sleep 1; done
  curl -sf "$url" >/dev/null || { echo "service not ready: $url"; exit 1; }
done
echo "stack up; running Playwright"
( cd apps/web && E2E_BASE_URL="http://localhost:$WEB_PORT" pnpm exec playwright test "$@" )
