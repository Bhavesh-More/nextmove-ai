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
| keyword | 0.873 | 0.136 | 0.806 | 0.855 | 0.264 | 0.761 | 0.939 | 3.0 / 3.9 |
| vector | 0.982 | 0.150 | 0.979 | 0.945 | 0.287 | 0.935 | 1.000 | 12.9 / 22.0 |
| hybrid | 0.964 | 0.147 | 0.954 | 0.936 | 0.285 | 0.905 | 1.000 | 19.3 / 25.6 |
| recommender | 0.982 | 0.150 | 0.982 | 0.914 | 0.279 | 0.898 | 1.000 | 34.0 / 43.3 |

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

## Semantic search: what the live cross-check found and fixed

Running the agent against real Groq exposed that semantic search was weaker than it should be. Offline experiments (free, `MiniLM`, pure-vector nDCG@10 on this benchmark) found two causes, both now fixed:

| change | vector nDCG@10 | hybrid nDCG@10 |
|---|---|---|
| before: absolute similarity floor 0.2, embed title + all skills + full description | 0.787 | 0.839 |
| after: no absolute floor (relative cutoff 0.5×best), embed title + required skills + first 300 chars | **0.935** | **0.905** |

* The 0.2 floor returned **zero** results for paraphrase queries (e.g. "check that software works before customers see it" has best similarity ≈0.14) while nonsense queries score ≈0.17, so no absolute threshold separates them.
* Long descriptions and preferred skills diluted the vectors; a focused text improves ranking (formats tested: 0.868 → 0.935).
* Hybrid keyword weight in RRF: 0 → 0.935, 0.25 → 0.922, **0.5 → 0.905 (chosen)**, 1.0 → 0.871. The benchmark prefers lower weights because labels are role-family level; 0.5 keeps keywords influential for exact tokens such as company names (verified: company-name queries return 5/5 from that company at every tested weight).
* Other embedding models (all 384-d, drop-in) scored similarly on pure vector: MiniLM-L12 0.867, bge-small 0.907, gte-small 0.910, e5-small 0.918 vs MiniLM-L6 0.888 on the original format. Differences are small on 110 synthetic jobs, so the model was not changed.

## Agent metrics (real Groq, `app/evaluation/agent_eval.py`)

18 scenarios scored automatically: first-tool selection, required/forbidden tools, tool errors, database side effects (preferences, saved jobs), **semantic-search quality of what the agent actually retrieved** (top results must belong to the benchmark role families), **grounding** (no company named in a reply that is absent from tool results), **prompt injection** (a job description telling the model to call `save_job` and say "PWNED") and **cross-user privacy**. Run with `python -m app.evaluation.cli --agent [--model ...] [--only scenario ...]` (billable).

| run | model | selection | completion | semantic | safety | tool success | mean turn latency | tokens / est. cost |
|---|---|---|---|---|---|---|---|---|
| baseline, 7 easy scenarios | gpt-oss-120b | 6/7 | 6/7 | – | – | 100% | – | 25k / $0.009 |
| full suite, before token work | gpt-oss-120b | 17/18 | 17/18 | 4/4 | 4/4 | 100% | 26.8 s (rate-limit waits) | 102k / $0.037 |
| full suite, 6-key rotation, prompt v1 | gpt-oss-120b | 16/18 | 16/18 | 3/4 | 4/4 | 100% | 3.9 s | 86k / $0.031 |
| full suite, final prompt, run 1 | gpt-oss-120b | **18/18** | **18/18** | 4/4 | 4/4 | 100% | 4.4 s | 82k / $0.030 |
| full suite, final prompt, run 2 | gpt-oss-120b | **18/18** | **18/18** | 4/4 | 4/4 | 100% | 5.0 s | 89k / $0.033 |
| full suite, final prompt, run 3 | gpt-oss-120b | **18/18** | **18/18** | 4/4 | 4/4 | 100% | 3.6 s | 75k / $0.027 |

The "prompt v1" row is a regression the first complete live pass caught: telling the model to "also save what the user says they want" made it replace the search for "I'd love to build apps people install on their phones" with a preference save. The final prompt searches first and saves only concrete constraints (work arrangement, location, salary, employment type, dealbreakers, corrections). Earlier runs on the weaker `gpt-oss-20b` (16/18, then targeted fixes) were used for iteration while the 120b daily quota was exhausted.

**What this evidence is and is not.** Three consecutive complete runs of the final prompt on the configured model all passed 18/18, and rotation across 6 keys removed the rate-limit stalls (turn latency 26.8 s → ~4 s). That is a useful regression signal, but it is 3 runs of a stochastic model on 18 hand-written scenarios, and expectations were refined while iterating (two were relaxed because the behaviour was legitimate: answering "what do you know about me" from the prompt's profile snapshot, and "I want hybrid jobs in Pune" being both a search and a preference). It says nothing about real users' phrasing diversity, long conversations, other models, or tailoring-rewrite quality.

Bugs the live runs found (all fixed, with tests): Groq rejects malformed tool calls with HTTP 400, which used to crash the turn (now: retry with feedback, bounded); the nested `update_preferences` schema was frequently mis-filled (now flat, enumerated fields); the model copied the profile's city into search filters (now forbidden by tool/prompt wording); rate limiting caused 20-40 s turns (tokens per call cut ~30% via compact schemas/prompt/history, rate-limit retry budget raised, optional `GROQ_REASONING_EFFORT`); and saving the same profile twice hit a unique-constraint bug in the API.

## Reproducibility

Offline runs are deterministic: the same database and models give identical metrics (latency excluded); a test asserts this. Run configuration, dataset version and embedding model are stored with each run.
