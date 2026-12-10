# Progress
- Task 0 done: recon, IMPLEMENTATION_PLAN.md, .gitignore, .env.example, git init (main).
- Task 1 done: monorepo (pnpm+turbo), apps scaffolded; scripts/monorepo.test.mjs 6/6 pass; web+mobile lint+typecheck pass via turbo.
- Task 2 done: compose (pgvector pg16 + redis), alembic 0001, 8 backend tests pass.
- Task 3 done: app factory, health, error envelope, request id, CORS. 18 tests pass.
- Task 4 done: demo-auth dep (X-Demo-User, refused outside dev/test), resumes+profile API, migration 0002, celery task. 41 tests pass.
- Task 5 done: ingestion pkg (app/ingestion), migration 0003, demo fixtures (110 jobs), celery task jobs.ingest_demo + daily beat. 104 tests pass. Dev DB seeded with demo jobs.
- Task 6 done: see plan. Benchmark P@5 kw 0.50 / vec 0.675 / hybrid 0.60. Dev DB seeded+embedded. Test-pollution lessons: shared test DB; migration roundtrip now on scratch DB; indexer takes job_ids.
- Task 7 done (192 tests). Found+fixed bug: demo user row must commit before other sessions use it.
- Task 8 done. Groq facts: gpt-oss-120b no parallel tool calls; structured outputs not combinable with tools; avoid logprobs/logit_bias/messages[].name. Decision: LangGraph agent will call own GroqClient adapter (not langchain-groq).
- Task 9 done (260 tests). LangGraph tables are library-managed (excluded from alembic drift check). Agent init is non-fatal if PG is down (agent endpoints 503).
- Task 10 done (278 tests).
- Task 13 backend done (300 tests). Measured on dev DB: nDCG@10 keyword 0.76 vector 0.79 hybrid 0.84 recommender 0.90 (recommender advantage partly circular).
- Task 11 done (web: 91 tests, build ok). Backend now also returns match_score on /jobs list. api-client types generated via `pnpm --filter @nextmove/api-client generate`.
- Web verified in a REAL browser: scripts/e2e.sh (Postgres+Redis+API+Celery worker+next start+Playwright) = 23/23 passing (8 journeys + 15 responsive checks at desktop and Pixel 7). Groq key blanked in that run (no LLM spend). Port 3000 on this machine is taken by an unrelated docker project -> use WEB_PORT=3010.
- Next: Task 12 (Flutter), then 14 (remaining integration), 15 (production review + docs).
- Note: host port 8000 is used by an unrelated docker project (bugaboo-api); NextMove API dev port is 8010.

## Final status snapshot
- Backend: 302 pytest (+2 opt-in live deselected), ruff+mypy clean. Web: 92 Vitest, lint/typecheck/build clean, 23 Playwright. Mobile: 67 flutter test, flutter analyze clean.
- Mobile builds: iOS simulator build fails inside Flutter's own simulator packaging on this machine (Xcode 27 + Flutter 3.41; app-level iOS deployment target fixed to 15.0 so pods compile). Android assembleDebug: see below. `flutter build web` unavailable (web platform not enabled).
- Port notes: 3000 and 8000 are held by an unrelated docker project here; use API 8010 / WEB_PORT=3010.
- Not done / unverified: human-reviewed benchmark, live-Groq agent quality, PDF export, public job-feed provider, API Docker build, real auth.
- Android `flutter build apk --debug`: two attempts did not finish (10 min, then 28 min cap; Gradle downloading/hung; Android licenses are not accepted on this machine and I did not accept them). Result: UNVERIFIED, not a confirmed pass or fail.
