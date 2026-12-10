"""Reproducible retrieval comparison on the labelled demo corpus.

Ground truth = the generator's `role_family`. Queries are paraphrased so that lexical overlap with
descriptions is low. Scores are printed (run with -s) and thresholds are regression guards.
"""

import pytest

from app.evaluation.metrics import ndcg_at_k, precision_at_k
from app.retrieval.search import SearchFilters, SearchRequest, SearchService

BENCHMARK = [
    ("keep servers running smoothly and automate our releases", {"devops"}),
    ("make websites look great and respond quickly in the browser", {"frontend", "fullstack"}),
    ("teach computers to predict outcomes from data", {"ml", "genai"}),
    ("turn numbers into charts that executives understand", {"data_analyst"}),
    ("build apps people install on their phones", {"mobile"}),
    ("check that software works before customers see it", {"qa"}),
    ("build pipelines that move and clean company data", {"data_engineer"}),
    ("create chat assistants using large language models", {"genai"}),
]
K = 5


async def run_method(svc: SearchService, mode: str, demo_index) -> tuple[float, float]:
    p_scores, n_scores = [], []
    for query, relevant_families in BENCHMARK:
        page = await svc.search(SearchRequest(query=query, mode=mode, page_size=10, filters=SearchFilters()))
        rels = [
            1 if demo_index.role_family.get(h.job.external_id, "non-demo") in relevant_families else 0
            for h in page.items
        ]
        p_scores.append(precision_at_k(rels, K))
        n_scores.append(ndcg_at_k(rels, K, total_relevant=sum(
            1 for f in demo_index.role_family.values() if f in relevant_families)))  # fmt: skip
    return sum(p_scores) / len(p_scores), sum(n_scores) / len(n_scores)


@pytest.mark.parametrize("mode", ["keyword", "vector", "hybrid"])
async def test_benchmark_runs_and_reports(mode, demo_index, embedder, record_property) -> None:
    svc = SearchService(demo_index.session_factory, embedder)
    p, n = await run_method(svc, mode, demo_index)
    print(f"\n[benchmark] {mode:8s} P@{K}={p:.3f} nDCG@{K}={n:.3f}")
    record_property(f"{mode}_p@{K}", p)
    assert 0.0 <= p <= 1.0 and 0.0 <= n <= 1.0


async def test_semantic_methods_beat_keyword_on_paraphrased_queries(demo_index, embedder) -> None:
    svc = SearchService(demo_index.session_factory, embedder)
    kw = await run_method(svc, "keyword", demo_index)
    vec = await run_method(svc, "vector", demo_index)
    hyb = await run_method(svc, "hybrid", demo_index)
    assert vec[0] > kw[0]
    assert hyb[0] > kw[0]
    assert hyb[0] >= 0.5, f"hybrid P@{K} regressed: {hyb}"
