# Progress
- Task 0 done: recon, IMPLEMENTATION_PLAN.md, .gitignore, .env.example, git init (main).
- Task 1 done: monorepo (pnpm+turbo), apps scaffolded; scripts/monorepo.test.mjs 6/6 pass; web+mobile lint+typecheck pass via turbo.
- Task 2 done: compose (pgvector pg16 + redis), alembic 0001, 8 backend tests pass.
- Task 3 done: app factory, health, error envelope, request id, CORS. 18 tests pass.
- Task 4 done: demo-auth dep (X-Demo-User, refused outside dev/test), resumes+profile API, migration 0002, celery task. 41 tests pass.
- Task 5 done: ingestion pkg (app/ingestion), migration 0003, demo fixtures (110 jobs), celery task jobs.ingest_demo + daily beat. 104 tests pass. Dev DB seeded with demo jobs.
- Task 6 done: see plan. Benchmark P@5 kw 0.50 / vec 0.675 / hybrid 0.60. Dev DB seeded+embedded. Test-pollution lessons: shared test DB; migration roundtrip now on scratch DB; indexer takes job_ids.
- Next: Task 7 (deterministic scoring: app/ranking, hard exclusions, breakdown, evidence-based explanations, /recommendations; needs career_preferences table).
- Note: host port 8000 is used by an unrelated docker project (bugaboo-api); NextMove API dev port is 8010.
