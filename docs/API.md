# API

Base URL `http://localhost:8010`, versioned under `/api/v1`. Interactive docs at `/docs`; machine-readable contract in `packages/api-client/openapi.json` (regenerate with `pnpm --filter @nextmove/api-client generate`). The web app consumes generated TypeScript types from it; the Flutter models mirror the same schemas.

## Conventions

* **Identity:** development only. Send `X-Demo-User: <email>`; missing/invalid → `401 unauthorized`. The API refuses to start with demo auth outside development/test.
* **Errors:** every non-2xx body is `{"error": {"code": "not_found", "message": "...", "request_id": "...", "details": [...]?}}`. `X-Request-ID` is accepted and echoed. Common codes: `validation_error` (422), `not_found` (404; also used for other users' resources), `unsupported_media_type` (415), `payload_too_large` (413), `llm_not_configured` (503), `llm_rate_limited` (429, with `Retry-After`), `llm_unavailable` (502), `agent_unavailable` (503), `rerank_unavailable` (422).
* **Pagination:** `page` (≥1) and `page_size` (1-50, default 10); responses include `total`, `page`, `page_size`. Hybrid search totals are capped at the candidate pool (100).
* **Health:** `/health/live` always 200 if the process runs; `/health/ready` is 503 when Postgres or Redis is unreachable and lists each check.

## Endpoints

| Method | Path | Summary |
|---|---|---|
| `POST` | `/api/v1/agent/threads` | Create Thread |
| `GET` | `/api/v1/agent/threads` | List Threads |
| `GET` | `/api/v1/agent/threads/{thread_id}` | Get Thread |
| `POST` | `/api/v1/agent/threads/{thread_id}/messages` | Send Message |
| `GET` | `/api/v1/drafts/{draft_id}` | Get Draft |
| `PATCH` | `/api/v1/drafts/{draft_id}/changes/{change_id}` | Decide Change |
| `GET` | `/api/v1/drafts/{draft_id}/export` | Export Draft |
| `GET` | `/api/v1/evaluations` | List Runs |
| `POST` | `/api/v1/evaluations/run` | Start Run |
| `GET` | `/api/v1/evaluations/{run_id}` | Get Run |
| `GET` | `/api/v1/jobs` | List Jobs |
| `POST` | `/api/v1/jobs/search` | Search Jobs |
| `GET` | `/api/v1/jobs/{job_id}` | Get Job |
| `GET` | `/api/v1/jobs/{job_id}/match` | Get Job Match |
| `POST` | `/api/v1/jobs/{job_id}/save` | Save Job |
| `GET` | `/api/v1/preferences` | Get Preferences |
| `PUT` | `/api/v1/preferences` | Put Preferences |
| `GET` | `/api/v1/profile` | Read Profile |
| `PUT` | `/api/v1/profile` | Update Profile |
| `GET` | `/api/v1/recommendations` | Get Recommendations |
| `POST` | `/api/v1/resumes` | Upload Resume |
| `GET` | `/api/v1/resumes` | List Resumes |
| `GET` | `/api/v1/resumes/{resume_id}` | Get Resume |
| `GET` | `/api/v1/resumes/{resume_id}/drafts` | List Drafts |
| `POST` | `/api/v1/resumes/{resume_id}/tailor` | Tailor Resume |
| `GET` | `/api/v1/saved-jobs` | List Saved |
| `PATCH` | `/api/v1/saved-jobs/{job_id}` | Update Saved |
| `DELETE` | `/api/v1/saved-jobs/{job_id}` | Delete Saved |
| `GET` | `/health/live` | Live |
| `GET` | `/health/ready` | Ready |

## Key payloads

**`GET /api/v1/jobs`** query: `q`, `mode` (`keyword|vector|hybrid`), `sort` (`relevance|newest`), `location`, `role`, `employment_type[]`, `work_mode[]`, `experience_years`, `salary_min`, `skills[]`, `posted_within_days`, `rerank`, `page`, `page_size`. Items include the job summary, `snippet`, `score`, per-method ranks, and the caller's `match_score` (0-100) and `excluded` flag. `POST /jobs/search` takes the same options as JSON (`filters` object).

**`GET /api/v1/jobs/{id}/match`** returns the deterministic breakdown: `overall_score`, `skills_score`, `experience_score`, `preference_score` (+ role/location/work-mode/salary/seniority sub-scores), `matched_skills`, `missing_skills`, `unverified_skills`, `strengths[]`, `gaps[]`, `uncertainties[]` (each `{text, evidence}`), `excluded`, `exclusion_reasons[]`, and `explanation[]` lines `{kind: confirmed|unverified|missing|inferred|excluded, text, evidence[]}`.

**`PUT /api/v1/preferences`** body `{"preferences": [{"key", "value", "explicit": true, "source": "ui", "confidence": null}]}`. Keys: `preferred_roles`, `preferred_locations`, `work_modes`, `employment_types`, `salary_min`, `experience_level`, `industries`, `skills_to_learn`, `excluded_companies`, `excluded_work_modes`, `excluded_locations`, `excluded_employment_types`, `excluded_keywords`. The response reports `applied` per key (an inferred value never overrides an explicit one).

**`POST /api/v1/resumes`** multipart `file` (PDF ≤ `MAX_RESUME_SIZE_MB`) → `202` with `status: pending`; poll `GET /resumes/{id}` until `parsed` or `failed` (`error` explains why).

**`POST /api/v1/agent/threads/{id}/messages`** `{"content": "..."}` (1-4000 chars) → `{message_id, reply, steps, usage, tool_calls[]}` where each tool call is `{tool, arguments, ok, error?, latency_ms, step}`; the trace is the source of truth for what ran.

**`POST /api/v1/resumes/{id}/tailor`** `{"job_id"}` → draft with `matched_skills`, `missing_skills`, `unverified_skills`, `changes[]` (`original_text`, `suggested_text`, `evidence`, `decision`), `rejected_claims[]` (suggestions discarded for unsupported claims) and `llm_used`. `PATCH /drafts/{id}/changes/{cid}` sets `accepted|rejected|pending`; `GET /drafts/{id}/export?format=md|txt` applies **accepted** changes only.

**`POST /api/v1/evaluations/run`** `{methods?, ks?, include_fairness?}` → `202` queued; `GET /evaluations/{id}` returns `status`, `report` and flat `results`.
