# Progress
- Task 0 done: recon, IMPLEMENTATION_PLAN.md, .gitignore, .env.example, git init (main).
- Task 1 done: monorepo (pnpm+turbo), apps scaffolded; scripts/monorepo.test.mjs 6/6 pass; web+mobile lint+typecheck pass via turbo.
- Task 2 done: compose (pgvector pg16 + redis), alembic 0001, 8 backend tests pass.
- Task 3 done: app factory, health, error envelope, request id, CORS. 18 tests pass.
- Task 4 done: demo-auth dep (X-Demo-User, refused outside dev/test), resumes+profile API, migration 0002, celery task. 41 tests pass.
- Next: Task 5 (job ingestion: providers JSON/CSV, normalization, dedupe, expiry, fixtures).
- Note: host port 8000 is used by an unrelated docker project (bugaboo-api); NextMove API dev port is 8010.
