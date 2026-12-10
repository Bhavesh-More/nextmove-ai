# NextMove AI — Implementation Plan

## Environment (Task 0 findings)
- Repo was empty except `DESIGN.md` and a user `.env` (Groq keys; never read/committed). Not a git repo -> `git init` on `main`; existing global git identity used unchanged.
- Runtimes: node 22, pnpm 11, uv 0.11 (Python 3.12 pinned for LangGraph/torch compat), Flutter 3.41.5, Docker 29 (daemon up), no local Postgres running -> Postgres+pgvector and Redis via Docker Compose.
- Design authority: `DESIGN.md` ("Say Briefly": cream #fcfaf5, forest ink #1a3300, yellow highlighter, Bricolage/Inter/Roboto Mono, 6px buttons, 12px cards, flat, no heavy shadows). Tokens centralized in Tailwind v4 `@theme` (web) and `AppTheme` (Flutter).

## Architecture
Monorepo (pnpm + Turborepo): `apps/web` (Next.js App Router), `apps/mobile` (Flutter), `apps/api` (FastAPI, uv-managed), `packages/api-client` (types generated from OpenAPI), `packages/config`.
API layers: `api` (routes) -> `services` -> `repositories` -> SQLAlchemy `models`; `schemas` (Pydantic v2); `retrieval`, `ranking`, `agents`, `evaluation`, `workers` (Celery). Groq via adapter in `app/core/llm`; embeddings via local sentence-transformers behind an interface.

## Database plan
Postgres 16 + pgvector (`pgvector/pgvector:pg16`), Alembic only (no create_all). UUID PKs, created/updated_at. Tables per spec; `job_embeddings.embedding vector(384)` + HNSW index; `jobs.search_tsv` generated tsvector + GIN. JSONB only for flexible metadata. Separate `nextmove_test` DB.

## Agent architecture
LangGraph state graph: `agent` (Groq tool-calling) <-> `tools` (typed Pydantic tools, user-scoped), bounded steps, PostgreSQL checkpointer, structured preference memory in `career_preferences` (value/source/confidence/explicit flag, explicit > inferred, newest explicit wins). Untrusted text is passed as delimited data, never as instructions.

## API contract plan
Endpoints per master spec, `/api/v1`, uniform error envelope, request IDs. OpenAPI exported to `packages/api-client` -> TS types (openapi-typescript); Flutter models hand-typed with json_serializable matching the spec.

## Task breakdown / status
| # | Task | Status |
|---|------|--------|
| 0 | Recon + plan | done |
| 1 | Monorepo foundation | done (monorepo.test.mjs 6/6; web+mobile lint+typecheck green) |
| 2 | DB + infra (compose, migrations) | done (pytest 8/8: db conn, pgvector, migration roundtrip, redis; ruff+mypy clean). Readiness endpoint tested in Task 3 |
| 3 | FastAPI foundation | done (18/18 pytest; live uvicorn /health/ready verified) |
| 4 | Profile + resume | done (41/41 pytest; rule-based extractor, LLM extractor deferred to Task 8 by design; Celery task tested in eager mode, not against a live worker) |
| 5 | Job ingestion | done (104/104 pytest; JSON+CSV providers, normalization, dedupe, expiry, 110 labelled demo jobs, celery task+beat; public employer feed provider NOT implemented, extension point only; embeddings hooked in Task 6 via changed_job_ids) |
| 6 | Embeddings + hybrid retrieval | done (146/146 pytest, ruff+mypy clean). Real MiniLM embeddings, pgvector HNSW, tsvector GIN, RRF, SQL hard filters, optional cross-encoder (off by default), /jobs endpoints. Benchmark on 8 paraphrased queries over 110 demo jobs: P@5 keyword 0.50, vector 0.675, hybrid 0.60 (hybrid did NOT beat vector here; small synthetic corpus) |
| 7 | Recommendation scoring | done (192/192 pytest, ruff+mypy clean). Deterministic scorer (app/ranking), hard exclusions, evidence explanations (template-based, no LLM yet), career_preferences memory with explicit>inferred rules, /preferences, /recommendations, /jobs/{id}/match. Deviation: recommendations computed on demand, not persisted |
| 8 | Groq provider | done (222 pytest pass, 2 live tests deselected; adapter over httpx to Groq OpenAI-compatible Chat Completions, retries/backoff, strict structured outputs, usage+cost tracking). LIVE-VERIFIED: /models returns openai/gpt-oss-120b for the configured key. NOT live-verified: chat, tool-calling and structured output (billable; run `pnpm --filter @nextmove/api test:live-groq`) |
| 9 | LangGraph agent | done (260 pytest pass). 8 typed user-scoped tools, graph agent<->tools bounded by max_steps, PG checkpointer (restart-persistence tested on a fresh service+pool), conversations API, saved jobs, memory snapshot in prompt. Tested with a SCRIPTED LLM + real DB/services: tool dispatch, validation, failures, limits and isolation are verified; real-model tool SELECTION quality and prompt-injection resistance are NOT verified (need live Groq; Task 13 eval). create_resume_tailoring_draft tool added in Task 10 |
| 10 | Resume tailoring | done (278 pytest pass). Evidence validator rejects invented numbers/skills/proper nouns/overlong text; drafts with per-change accept/reject; export applies ONLY accepted changes (md/txt), original never modified; agent tool added. Verified with scripted LLM only; real-model rewrite quality unverified. PDF export not implemented |
| 11 | Web app | pending |
| 12 | Flutter app | code done: 67 `flutter test` pass + `flutter analyze` clean. Riverpod+Dio+GoRouter, typed json_serializable models, centralized ApiClient, tokens from DESIGN.md, bundled fonts. Screens: login/signup placeholders + dev-only demo access, dashboard, jobs+filters+detail+match evidence, agent chat, saved, profile+preferences, resume upload. Mobile BUILD status: see PROGRESS.md (Android licenses / iOS runtime not set up on this machine). Not exercised on a device/emulator against the live API; resume tailoring review is web-only |
| 13 | Evaluation | backend done (300 pytest pass): synthetic benchmark_v1 (22 personas x 110 demo jobs = 2420 RULE-DERIVED pairs, 0 human-reviewed, so the 200-manual-pairs target is NOT met), P@K/R@K/MRR/nDCG, 4 methods, explanation/fairness-regression/memory/tool-layer metrics, persisted runs + API + CLI. Agent tool-selection/completion are harness-tested with a scripted model only; real numbers need `python -m app.evaluation.cli --agent` (billable). Dashboard UI pending with Task 11 |
| 14 | Integration/E2E | done for web+API: scripts/e2e.sh runs Postgres+Redis+API+Celery worker+built Next.js+Playwright = 23/23 (8 journeys: auth placeholders, search/detail/save/status, profile+preferences persistence, resume upload+worker parse, tailoring draft, agent not-configured, evaluation run in worker; 15 responsive checks). Agent with a real LLM, and Flutter-against-live-API, NOT exercised |
| 15 | Production review | done with caveats: secret scan clean (tracked: only .env.example; no keys in tree/history/web bundle), migrations drift-checked, builds: web OK, api wheel OK, docs written. NOT verified: API Docker image build, Android/iOS app builds (see PROGRESS.md), live-Groq behaviour, real authentication (absent by design) |

## Testing strategy
TDD per task. Backend: pytest + httpx + pytest-asyncio against real Postgres+pgvector; Groq mocked (respx). Web: Vitest + RTL + Playwright. Flutter: flutter test + analyze. Live Groq smoke test is a separate opt-in command.

## Assumptions
- Evaluation dataset target 200 pairs is generated from labelled synthetic demo data; any shortfall will be reported honestly.
- Demo auth is dev-only; backend refuses to start with it enabled outside `APP_ENV=development`.
