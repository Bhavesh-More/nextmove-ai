# Evaluation

Run it: `./scripts/e2e.sh` exercises it in a browser; from the API: `POST /api/v1/evaluations/run` (queued to the Celery worker) or `cd apps/api && PYTHONPATH=. uv run python -m app.evaluation.cli`. Results are persisted in `evaluation_runs` / `evaluation_results` and shown on the web dashboard (`/app/evaluations`). Metric formulas live in `app/evaluation/metrics.py` and are unit-tested against hand-computed values.

## Benchmark (`benchmark_v1`) — read this first

* **Synthetic.** 22 generated personas (2 per role family: one title-style query, one paraphrased-intent query) × 110 fictional demo jobs = **2,420 judged pairs**.
* **Labels are rule-derived, not human-reviewed.** Grade 3 = same role family, 1-2 = documented adjacent families (`scripts/generate_benchmark.py`), else 0. **Zero pairs were manually reviewed**, so the original goal of ≥200 *manually reviewed* pairs is **not met**. The pair count is large only because labels are generated.
* The `recommender` method ranks with persona skills taken from the same pools that generated the jobs, so its advantage is **optimistic/circular**. Do not read it as real-world accuracy.
* Corpus size (110 jobs) is small; differences between methods are indicative, not statistically tested.

## Retrieval results (measured on this repo's dev database)

| method | P@5 | R@5 | nDCG@5 | P@10 | R@10 | nDCG@10 | MRR | latency p50/p95 ms |
|---|---|---|---|---|---|---|---|---|
| keyword | 0.873 | 0.136 | 0.806 | 0.855 | 0.264 | 0.761 | 0.939 | 3.2 / 6.1 |
| vector | 0.855 | 0.132 | 0.830 | 0.850 | 0.263 | 0.787 | 0.909 | 18.4 / 37.3 |
| hybrid | 0.927 | 0.142 | 0.875 | 0.914 | 0.280 | 0.839 | 1.000 | 27.1 / 31.4 |
| recommender | 0.982 | 0.150 | 0.982 | 0.918 | 0.280 | 0.900 | 1.000 | 45.8 / 70.2 |

(`keyword` = Postgres full-text, `vector` = pgvector MiniLM, `hybrid` = RRF fusion, `recommender` = deterministic scorer over a hybrid candidate pool.) Latency is the server-side search time in the offline runner, not API latency. Recall@K is low by construction: each persona has dozens of relevant jobs, so only compare it across methods.

## Other measured checks

| check | result | what it actually measures |
|---|---|---|
| Explanation evidence coverage | 100% of 3097 lines | every template explanation line carries ≥1 evidence reference |
| Unsupported claim rate | 0% | skills named in explanations that appear in neither the job nor the candidate data |
| Structured output validity | 100% | match payloads validate against the response schema |
| Fairness regression | passed (8 protected-attribute variants, max score delta 0, rank changes 0) | the deterministic scorer ignores names, gender, age proxies, nationality, religion, family status |
| Preference memory accuracy | 100% (8 scenarios) | replays scripted updates through the real conflict rule |
| Tool-layer success | 100% (8 calls) | typed tools execute correctly on real data (no LLM) |

**What these do *not* show.** The explanation metrics grade our *templates*, not LLM prose. The fairness check is a regression guard on controlled synthetic profiles; it is **not a bias audit** and says nothing about real-world outcomes. API latency, error rate under load, and real-model token cost are not measured by the offline run.

## Agent metrics (not yet measured with a real model)

`app/evaluation/agent_eval.py` defines 7 scenarios and computes tool-selection accuracy, tool-execution success and task completion. The harness math is verified with scripted models only. **No agent numbers are reported** because they need a live model: run `python -m app.evaluation.cli --agent` (billable) and the numbers will be stored with token usage and estimated cost. Until then the dashboard shows "Not run".

## Reproducibility

Offline runs are deterministic: the same database and models give identical metrics (latency excluded); a test asserts this. Run configuration, dataset version and embedding model are stored with each run.
