# Architecture

## System

`apps/api` is a FastAPI service (routes → services → repositories/models, Pydantic schemas at the edge). It owns all data, the LLM key and the embedding model. `apps/web` and `apps/mobile` are thin clients of one REST contract (`/api/v1`, OpenAPI exported to `packages/api-client`). Long-running work (resume parsing, ingestion, evaluation runs) runs in Celery workers over Redis; request handlers only enqueue. The only inline LLM work is the agent turn and tailoring, both time-bounded.

## Database (PostgreSQL 16 + pgvector, Alembic-only schema)

Tables: `users`, `candidate_profiles`, `candidate_skills`, `candidate_experience`, `candidate_education`, `career_preferences`, `resumes`, `resume_facts`, `resume_drafts`, `resume_draft_changes`, `job_sources`, `jobs`, `job_embeddings`, `saved_jobs`, `conversations`, `conversation_messages`, `evaluation_runs`, `evaluation_results`. UUID primary keys, `created_at/updated_at`, foreign keys with cascade. JSONB is used only for flexible payloads (preference values, drafts' evidence, traces, reports). `jobs.search_tsv` is a generated weighted `tsvector` (GIN index); `job_embeddings.embedding` is `vector(384)` with an HNSW cosine index. LangGraph's own checkpoint tables are created by its saver and excluded from Alembic's drift check. A test asserts models and migrations have no drift.

Deviation from the original plan: recommendations are computed on demand (deterministic, cheap) rather than stored, so there is no `recommendations`/`match_explanations` table.

## Retrieval pipeline (`app/retrieval`)

1. Hard constraints become SQL predicates (active status, location, employment type, work mode, experience, salary, skills, freshness). Unknown salary is kept (it cannot be verified against a constraint); known-too-low is dropped.
2. Keyword: `plainto_tsquery` lexemes OR-ed, ranked by `ts_rank_cd` (title weighted over company over description).
3. Vector: local MiniLM embedding of the query, cosine distance on pgvector. No absolute similarity floor (it emptied legitimate paraphrase searches); matches below half the best similarity are trimmed. Each job is embedded as *title + required skills + first 300 characters* (stamped with a text-format version so format changes trigger re-embedding).
4. Fusion: weighted Reciprocal Rank Fusion (k=60; keyword 0.5, vector 1.0) over the two ranked lists. Rank-based, so no score normalisation is needed. The weights were chosen from measurements (see docs/EVALUATION.md).
5. Optional cross-encoder rerank of the top N (disabled unless `ENABLE_RERANK=true`).
6. Pagination over the fused pool (cap 100 candidates per retriever). Latency per stage is returned and logged.

Embeddings are regenerated only when a job's content hash changes (`JobIndexer`).

## Ranking (`app/ranking`) — no LLM involved

```
overall = 0.40·skills + 0.25·experience_group + 0.35·preference_group
skills            = 0.75·required_coverage + 0.25·preferred_coverage     (confirmed skill = 1, mentioned only in resume text = 0.5)
experience_group  = 0.60·experience_fit + 0.40·seniority_fit
preference_group  = 0.40·role + 0.25·location + 0.20·work_mode + 0.15·salary
```
Hard exclusions (excluded company / work mode / location / employment type / keyword, inactive job) are evaluated first and force `overall = 0`, independent of the weights. Unknown data yields a neutral sub-score *and* an entry in `uncertainties`. Explanations are template-built from the structured result; each line carries its evidence strings and is labelled confirmed / unverified / missing / inferred. A skill mentioned in resume text but not on the profile is "unverified" (partial credit) and is **not** reported as a gap.

## Agent (`app/agents`)

LangGraph state graph: `agent` (Groq chat with tool schemas) → conditional → `tools` (execute each call) → back to `agent`; a `limit` node ends runaway loops after `max_steps` and answers each pending tool call with a `step_limit` error so history stays valid. State (messages, steps, trace, usage) is checkpointed in Postgres per thread, so conversations survive restarts (tested with a fresh service and connection pool). The history sent to the model is windowed and repaired so every tool call has a reply.

Reliability measures found necessary with the real model: tool schemas are flat, enumerated and token-compacted (no pydantic titles/nullable wrappers); if Groq rejects a tool call (HTTP 400 `tool_use_failed`) the agent retries up to twice with transient feedback and otherwise answers honestly that nothing was changed; the system prompt (~540 tokens) carries a tool-choice policy and is kept small because the plan allows only ~8K tokens/minute; older tool outputs are shrunk in history; 429s get a larger retry budget honouring `retry-after`; trace entries keep (truncated) tool outputs for auditing.

Tools (Pydantic in/out, `extra=forbid`): `search_jobs`, `get_job_details`, `get_candidate_profile`, `update_preferences`, `get_recommendations`, `get_job_match`, `save_job`, `get_saved_jobs`, `create_resume_tailoring_draft`. **No tool accepts a user id**; the acting user comes from the authenticated request. Each call has a timeout, errors become structured results (`invalid_arguments`, `not_found`, `timeout`, `invalid_output`, `internal_error`) and are fed back to the model; the API returns the full trace so UIs show what actually ran. Job and resume text reaches the model only inside `untrusted_*` fields with a notice, and the system prompt states that such text is data.

## Memory

Two layers. (1) Structured preferences in `career_preferences` (key, JSON value, `explicit`, `source`, `confidence`, timestamps) with the rule *explicit beats inferred; otherwise newest wins* implemented once (`should_apply`) and used by the service and the evaluator. (2) Conversation state in the LangGraph checkpoint. Each turn the system prompt receives a fresh snapshot of profile + preferences read from the database, not recalled from chat history.

## Groq integration (`app/llm`)

A small adapter over Groq's OpenAI-compatible Chat Completions endpoint (httpx), configured by `GROQ_API_KEY`, `GROQ_BASE_URL`, `GROQ_MODEL`. Based on the official docs read at implementation time: `openai/gpt-oss-120b` supports tool use but not parallel tool calls; strict structured outputs cannot be combined with tools; `logprobs`, `logit_bias`, `top_logprobs` and `messages[].name` are rejected. The adapter never sends them. Features: retries with backoff on 429/5xx/timeouts honouring `retry-after`, typed errors (auth, rate limit, unavailable model, malformed response), strict JSON-schema structured outputs validated with Pydantic, token and estimated-cost tracking. Multiple keys are supported through a `KeyPool` (`app/llm/keys.py`): sticky use of one key, immediate switch on 429 (cooldown from `retry-after` or the "try again in 2m54s" hint; 1 h default for daily limits), permanent drop on 401/403, 5xx retried on the same key, bounded waiting (cooldowns over 30 s fail fast with `429 llm_rate_limited`). Keys are never logged, returned or placed in error messages (status/health expose counts and timings only). A free `/models` check confirmed the configured model is available; chat/tool/structured calls are covered by mocked tests plus opt-in live tests.

## Background processing

Celery tasks: `resumes.parse`, `jobs.ingest_demo` (daily beat), `evaluation.run` (retrieval/explanation/fairness/memory/tool layer; the live-LLM agent evaluation is CLI-only). Duplicate deliveries are idempotent (`execute` ignores finished runs).

## Error handling

Uniform envelope `{"error": {"code", "message", "request_id", "details?"}}`, request ids on every response, validation errors as 422, unhandled exceptions as a generic 500 without stack traces. Readiness distinguishes liveness from database/Redis. The app boots even if Postgres is down (agent endpoints then return `503 agent_unavailable`). Clients map network failures and timeouts to friendly messages and never display raw server errors.

## Security notes

Server-side-only secrets; parameterised SQL; upload validation (extension, content type, magic bytes, size, server-generated storage keys); per-user ownership checks on every resource (404, not 403, for foreign ids); CORS limited to configured origins; third-party text rendered as plain text in clients and fenced in prompts. Not covered: real authentication, rate limiting, malware scanning of uploads, object storage (local storage sits behind an interface), formal prompt-injection testing against the live model.
