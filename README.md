# NextMove AI

An AI career companion for students and early-career professionals. Upload a resume, tell an agent what you want, and get jobs ranked with plain-language, evidence-cited reasons: what you match, what you are missing, and what the system is unsure about.

> **Status: working MVP, development identity only.** Authentication is a placeholder (see [Auth](#authentication)). All job listings in this repo are **fictional demonstration data**. Several quality claims are explicitly *unverified*; see [Known limitations](#known-limitations).

## What is implemented

| Area | What exists |
|---|---|
| Resume intelligence | PDF upload (type/magic-byte/size checks), background parsing (Celery), rule-based extraction of skills / experience / education / projects / certifications into an editable profile |
| Career memory | Structured preferences with source, explicit-vs-inferred flag and confidence; explicit beats inferred, newest explicit wins; persisted in Postgres |
| Job ingestion | JSON + CSV providers, normalization, URL-hash + source-id + content dedupe, change detection (no re-embedding of unchanged jobs), expiry, 110 labelled demo jobs, daily Celery beat schedule |
| Hybrid search | Postgres full-text (GIN) + pgvector (HNSW, 384-d MiniLM) fused with weighted Reciprocal Rank Fusion, SQL hard filters, optional cross-encoder rerank (off by default), pagination, latency reporting |
| Recommendations | Deterministic documented scoring formula, hard exclusions, score breakdown, evidence-cited explanations that separate confirmed / unverified / missing |
| Career agent | LangGraph tool-calling agent on Groq with 9 typed, user-scoped tools, bounded steps, Postgres checkpointing, execution traces |
| Resume tailoring | Evidence-validated rewrite suggestions, per-change accept/reject, export of accepted changes only (original never modified) |
| Evaluation | Benchmark, P@K / R@K / MRR / nDCG, explanation grounding, fairness regression, preference-memory and tool-layer checks, persisted runs, dashboard |
| Web | Next.js app (all screens) |
| Mobile | Flutter app (login/signup placeholders, demo access, dashboard, agent, jobs, detail + match, saved, profile/preferences, resume upload) |

## Architecture (short)

```
 Next.js (apps/web) ─┐                      ┌─ Celery worker (resume parse, ingestion, evaluation)
 Flutter (apps/mobile)├─► FastAPI (apps/api) ┤
                      │   routes→services→   └─ Redis (broker + cache)
 packages/api-client ─┘   repositories→models
 (OpenAPI → TS types)         │        │
                       PostgreSQL+pgvector    Groq API (server-side key only)
```

Details: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md). API: [docs/API.md](docs/API.md). Evaluation: [docs/EVALUATION.md](docs/EVALUATION.md). Planning/progress: [IMPLEMENTATION_PLAN.md](IMPLEMENTATION_PLAN.md), [PROGRESS.md](PROGRESS.md). Design authority: [DESIGN.md](DESIGN.md).

## Stack

Turborepo + pnpm · Next.js 16 (App Router, Cache Components), React 19, Tailwind v4, Zod, React Hook Form · Flutter 3.41 (Material 3), Riverpod, Dio, GoRouter, json_serializable · Python 3.12, FastAPI, Pydantic v2, SQLAlchemy 2 (async), Alembic, Celery, LangGraph · PostgreSQL 16 + pgvector · Redis · Groq (`openai/gpt-oss-120b` by default) · sentence-transformers (`all-MiniLM-L6-v2`) · Vitest, Playwright, pytest, flutter_test.

## Prerequisites

Node 22 + pnpm 11, [uv](https://docs.astral.sh/uv/) (Python 3.12), Docker, Flutter 3.41 (for mobile). First run downloads the MiniLM model (~90 MB) from Hugging Face.

## Setup

```bash
cp .env.example .env          # then edit; never commit .env
pnpm install
docker compose up -d          # Postgres+pgvector (5432) and Redis (6379), with healthchecks and volumes
cd apps/api
uv sync
uv run alembic upgrade head   # migrations are the only way tables are created (LangGraph owns its checkpoint tables)
uv run python -c "from app.workers.tasks import ingest_demo_jobs; print(ingest_demo_jobs())"   # load + embed demo jobs
```

### Environment variables

See [.env.example](.env.example). Key ones: `DATABASE_URL`, `REDIS_URL`, `GROQ_API_KEY` (+ optional `GROQ_API_KEYS`, comma-separated, for rotation) / `GROQ_BASE_URL` (default `https://api.groq.com/openai/v1`) / `GROQ_MODEL` (default `openai/gpt-oss-120b`), `EMBEDDING_MODEL`, `CROSS_ENCODER_MODEL`, `ENABLE_RERANK`, `CORS_ORIGINS`, `MAX_RESUME_SIZE_MB`, `STORAGE_DIR`, `DEMO_AUTH_ENABLED`. **Key rotation:** put extra keys in `GROQ_API_KEYS=gsk_b,gsk_c,...` (the primary stays in `GROQ_API_KEY`). The client uses one key until it hits a rate/quota limit (per-minute or daily), then switches to the next available key immediately; a limited key is retried after the cooldown Groq asks for, a rejected key (401/403) is dropped for good. `GET /health/llm` shows counts only (configured / active / cooling down / rejected), never keys. Note that keys from the same Groq organisation share one quota, so rotation only helps with keys from different organisations/accounts. The Groq keys are read **only by the Python API**; the web/mobile apps never see it. The API starts without a key; the agent endpoints then answer `503 llm_not_configured`.

## Running (Turborepo shortcuts; `npm run` and `pnpm` both work)

```bash
npm run setup          # install, start Postgres+Redis, migrate, load + embed demo jobs (first time only)
npm run dev            # web + API + Celery worker together (starts Postgres/Redis first if they are down)
npm run dev:web        # just the Next.js app            (WEB_PORT, default 3010 -> http://localhost:3010)
npm run dev:api        # just the FastAPI server         (API_PORT, default 8010; CORS follows WEB_PORT)
npm run dev:worker     # just the Celery worker (resume parsing, evaluation runs)
npm run dev:backend    # API + worker
npm run dev:mobile     # Flutter app; needs an emulator/device: npm run dev:mobile -- -d <device-id>
npm run infra:up       # / infra:down   Postgres + Redis only
npm run migrate        # / seed         database migrations / demo jobs
npm run jobs:sync      # pull REAL postings (Remotive + Arbeitnow public APIs), English tech roles only; also runs every 6 h under beat
```

Every `dev*` task depends on the root `infra:up` task in `turbo.json`, so one command is enough. The web app defaults to **http://localhost:3010** (3000 and 8000 are often taken by other local projects such as Gitea; override with e.g. `WEB_PORT=3005 npm run dev`), `API_URL=http://192.168.1.20:8010 npm run dev:mobile` (physical device; Android emulators automatically use `10.0.2.2`). The web app gets `NEXT_PUBLIC_API_URL` and the dev-only demo login from the same defaults; set `NEXT_PUBLIC_DEMO_AUTH=false` to hide it. Run the beat scheduler with `pnpm --filter @nextmove/api beat` if you want the daily demo-job refresh.

Without Turborepo, the underlying commands are still `cd apps/api && uv run uvicorn app.main:app_factory --factory --reload --port 8010`, `uv run celery -A app.workers.celery_app worker -l info`, `cd apps/web && pnpm dev`, and `cd apps/mobile && flutter run`.

OpenAPI docs: `http://localhost:8010/docs`. Regenerate the shared TS types after API changes: `pnpm --filter @nextmove/api-client generate`.

## Testing

```bash
npm run test:web | test:api | test:mobile    # one app via turbo
pnpm test && pnpm lint && pnpm typecheck     # every app via turbo (api, web, mobile)
cd apps/api && uv run pytest                  # needs docker compose up; uses a separate nextmove_test database
cd apps/web && pnpm test                      # Vitest + Testing Library
cd apps/mobile && flutter test && flutter analyze
npm run e2e                                   # full stack + real browser (Playwright). uses WEB_PORT, default 3010
```

* The regular suites **never call Groq**: the key is blanked in tests and the LLM is a scripted fake.
* Opt-in, billable live checks: `pnpm --filter @nextmove/api test:live-groq` (tiny chat + tool call) and `python -m app.evaluation.cli --agent`. A free check that your key and model are valid: `pnpm --filter @nextmove/api check:groq-models`.

## Authentication

There is **no real authentication yet**. Login/signup screens (web and mobile) are placeholders that send nothing to the backend and store nothing. For local development only, a clearly labelled demo identity (an email sent as `X-Demo-User`) is available. The API refuses to start with demo auth enabled outside `APP_ENV=development|test`; the web app hides it unless `NEXT_PUBLIC_DEMO_AUTH=true`; the mobile app enables it by default only in debug builds. Auth code is isolated (`apps/web/lib/auth`, `apps/mobile/lib/core/auth`, `apps/api/app/api/deps.py`) so a real provider can replace it.

## Docker

`docker compose up -d` starts Postgres+pgvector and Redis (verified). `docker compose --profile app up --build` additionally builds `apps/api/Dockerfile` for the API and worker; **that image build has not been run** (the `uv.lock` pulls a large `torch`), and the image sets `APP_ENV=production` with demo auth off, so until real authentication exists it will answer `401` to every protected route. Treat it as a starting point, not a deployment.

## Resume review and live jobs

* **Resume fit** (`GET /api/v1/jobs/{id}/resume-fit`, UI: *Review my resume* on any job): a deterministic rubric over your latest parsed resume and the posting: required skills (45%), nice-to-have (10%), experience level (20%), job-title keywords (15%), resume completeness (10%). Every requirement shows the posting sentence and the resume line it was judged on; recommendations are prioritised and cite their evidence. No LLM is involved, so nothing can be invented.
* The **outlook band** (strong / good / partial / weak) is *not* a shortlisting probability: no one can compute one from a resume and a posting, so the UI says so. If fewer than 40% of required skills are covered the band is capped at "weak" whatever else scores.
* Tailoring drafts (`Review tailored resume`) now show the target job, its original posting link, and the same requirement-vs-resume evidence next to the reworded bullets.
* Job lists can be filtered to **Real postings** or **Demo** listings. Evaluation benchmarks use demo jobs only.

## Known limitations

* **Benchmark labels are synthetic and rule-derived, not human-reviewed.** The "200 manually reviewed pairs" goal is **not met**. See [docs/EVALUATION.md](docs/EVALUATION.md).
* **Agent quality is measured on a small live suite, not exhaustively.** 18 scenarios (tool selection, side effects, semantic retrieval quality, grounding, prompt injection, privacy) passed 18/18 in three consecutive runs on `gpt-oss-120b` with the final prompt. That is a regression signal from a stochastic model and hand-written scenarios, not proof of general quality; tailoring-rewrite quality with Groq is unmeasured. Details in [docs/EVALUATION.md](docs/EVALUATION.md).
* The free Groq plan limits `gpt-oss-120b` to ~8K tokens/minute and 200K tokens/day; long agent turns can be throttled (the API returns `429 llm_rate_limited` with `Retry-After` when retries are exhausted).
* Resume extraction is rule-based (heuristic section parsing), not LLM-based. PDF export of tailored resumes is not implemented (Markdown/text only). Real postings come from two public no-auth feeds (Remotive, Arbeitnow) filtered to English postings naming at least two known skills; they are a small sample (about a hundred), not a market view, and skill extraction is vocabulary-based.
* Mobile: `flutter test` and `flutter analyze` pass; see PROGRESS.md for what builds on which toolchain. The app has not been run on a device against the live API.
* Search/ranking quality was measured only on 110 fictional demo jobs.
* No production deployment configuration beyond local Docker Compose.
