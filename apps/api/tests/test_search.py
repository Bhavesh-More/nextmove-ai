import uuid
from datetime import UTC, datetime

import pytest

from app.ingestion.providers import RawJob
from app.ingestion.service import IngestionService, SourceInfo
from app.retrieval.indexer import JobIndexer
from app.retrieval.rerank import Reranker
from app.retrieval.search import SearchFilters, SearchRequest, SearchService
from tests.test_job_ingestion import ListProvider


@pytest.fixture
def search(demo_index, embedder) -> SearchService:
    return SearchService(demo_index.session_factory, embedder)


def req(q: str | None = None, **kw) -> SearchRequest:
    filters = {k: kw.pop(k) for k in list(kw) if k in SearchFilters.model_fields}
    return SearchRequest(query=q, filters=SearchFilters(**filters), **kw)


def family_of(demo_index, hit) -> str:
    return demo_index.role_family.get(hit.job.external_id, "non-demo")


async def test_keyword_mode_finds_exact_terms(search) -> None:
    page = await search.search(req("Flutter", mode="keyword", page_size=20))
    assert page.items, "expected keyword hits for 'Flutter'"
    for hit in page.items:
        text = f"{hit.job.title} {hit.job.required_skills} {hit.job.preferred_skills}".lower()
        assert "flutter" in text


async def test_vector_mode_matches_paraphrase_without_shared_keywords(search, demo_index) -> None:
    q = "keep servers running smoothly and automate our releases"
    vec = await search.search(req(q, mode="vector", page_size=10))
    top = [family_of(demo_index, h) for h in vec.items[:5]]
    # Observed: MiniLM ranks devops first but pulls in backend (adjacent infra/service work). We assert the
    # semantic neighbourhood rather than an exact family: devops leads, and no unrelated families intrude.
    assert top[0] == "devops", top
    assert top.count("devops") >= 2, top
    assert set(top) <= {"devops", "backend", "fullstack", "data_engineer"}, top


async def test_hybrid_recovers_both_lexical_and_semantic_signal(search, demo_index) -> None:
    page = await search.search(req("people who teach computers to predict outcomes from data", mode="hybrid"))
    top = [family_of(demo_index, h) for h in page.items[:5]]
    assert sum(f in {"ml", "genai", "data_engineer", "data_analyst"} for f in top) >= 4, top


async def test_hybrid_reports_per_method_ranks_and_unique_jobs(search) -> None:
    page = await search.search(req("python backend api", mode="hybrid", page_size=30))
    ids = [h.job.id for h in page.items]
    assert len(ids) == len(set(ids)), "duplicate job in fused results"
    assert any(h.keyword_rank is not None and h.vector_rank is not None for h in page.items)
    assert page.items == sorted(page.items, key=lambda h: -h.score)


async def test_location_filter_is_a_hard_constraint(search) -> None:
    page = await search.search(req("software engineer", location="Pune", page_size=50))
    assert page.items
    assert all(h.job.city == "Pune" for h in page.items)


async def test_employment_type_filter_is_hard_even_when_semantically_close(search) -> None:
    page = await search.search(req("python backend engineer", employment_type=["internship"], page_size=50))
    assert page.items
    assert all(h.job.employment_type == "internship" for h in page.items)


async def test_work_mode_and_skill_filters(search) -> None:
    page = await search.search(req("developer", work_mode=["remote"], skills=["python"], page_size=50))
    for h in page.items:
        assert h.job.work_mode == "remote"
        assert "python" in h.job.required_skills + h.job.preferred_skills


async def test_experience_filter_excludes_jobs_needing_more_years(search) -> None:
    page = await search.search(req("engineer", experience_years=0, page_size=50))
    assert page.items
    assert all((h.job.experience_min_years or 0) <= 0 for h in page.items)


async def test_salary_filter_excludes_known_lower_pay(search) -> None:
    page = await search.search(req("engineer", salary_min=2000000, page_size=50))
    for h in page.items:
        top = h.job.salary_max or h.job.salary_min
        assert top is None or top >= 2000000


async def test_posted_within_days_uses_injected_clock(search) -> None:
    now = datetime(2026, 3, 1, tzinfo=UTC)
    page = await search.search(req("engineer", posted_within_days=30, page_size=50), now=now)
    assert page.items
    cutoff = datetime(2026, 1, 30, tzinfo=UTC)
    assert all((h.job.posted_at or h.job.first_seen_at) >= cutoff for h in page.items)
    none = await search.search(
        req("engineer", posted_within_days=1, page_size=50), now=datetime(2027, 1, 1, tzinfo=UTC)
    )
    assert none.items == []


async def test_pagination_is_stable_and_disjoint(search) -> None:
    p1 = await search.search(req("engineer", page=1, page_size=5))
    p2 = await search.search(req("engineer", page=2, page_size=5))
    ids1, ids2 = {h.job.id for h in p1.items}, {h.job.id for h in p2.items}
    assert len(p1.items) == 5 and len(p2.items) == 5
    assert not ids1 & ids2
    assert p1.total == p2.total and p1.total >= 10
    last = await search.search(req("engineer", page=(p1.total // 5) + 5, page_size=5))
    assert last.items == []


async def test_no_query_lists_newest_first(search) -> None:
    page = await search.search(req(None, page_size=20))
    dates = [h.job.posted_at for h in page.items if h.job.posted_at]
    assert dates == sorted(dates, reverse=True)


async def test_expired_jobs_never_returned(demo_index, embedder) -> None:
    token = uuid.uuid4().hex[:8].replace("0", "a")
    sf = demo_index.session_factory
    ing = IngestionService(sf)
    live = RawJob(external_id="a", title=f"Quokka{token} Handler", company=f"QCo {token}",
                  description="Requirements\n- Python", url=f"https://q.test/{token}/a")  # fmt: skip
    dead = RawJob(external_id="b", title=f"Quokka{token} Wrangler", company=f"QCo2 {token}",
                  description="Requirements\n- Python", url=f"https://q.test/{token}/b",
                  expires_at="2020-01-01")  # fmt: skip
    await ing.ingest(SourceInfo(name=f"q-{token}", kind="json"), ListProvider([live, dead]))
    await JobIndexer(sf, embedder).index_pending()
    page = await SearchService(sf, embedder).search(req(f"Quokka{token}", mode="keyword"))
    assert [h.job.title for h in page.items] == [f"Quokka{token} Handler"]


class ReverseReranker:
    def __init__(self) -> None:
        self.calls = 0

    def rerank(self, query: str, docs: list[str]) -> list[float]:
        self.calls += 1
        return [float(i) for i in range(len(docs))]  # prefers later docs -> reverses order


async def test_reranker_applied_only_when_requested(demo_index, embedder) -> None:
    rr: Reranker = ReverseReranker()
    svc = SearchService(demo_index.session_factory, embedder, reranker=rr)
    base = await svc.search(req("react frontend", rerank=False, page_size=10))
    assert rr.calls == 0
    reranked = await svc.search(req("react frontend", rerank=True, page_size=10, rerank_top_n=10))
    assert rr.calls == 1
    assert [h.job.id for h in reranked.items] == [h.job.id for h in reversed(base.items)]


async def test_rerank_without_configured_reranker_is_rejected(search) -> None:
    with pytest.raises(ValueError, match="reranker"):
        await search.search(req("x", rerank=True))


async def test_real_cross_encoder_prefers_relevant_job(demo_index, embedder) -> None:
    from app.retrieval.rerank import CrossEncoderReranker

    svc = SearchService(
        demo_index.session_factory, embedder,
        reranker=CrossEncoderReranker("cross-encoder/ms-marco-MiniLM-L-6-v2"),
    )  # fmt: skip
    page = await svc.search(req("flutter mobile app developer", rerank=True, rerank_top_n=20, page_size=5))
    families = [demo_index.role_family.get(h.job.external_id, "non-demo") for h in page.items[:3]]
    assert "mobile" in families, families


async def test_latency_is_reported(search) -> None:
    page = await search.search(req("python"))
    assert page.latency_ms > 0
    assert {"keyword", "vector"} <= set(page.timings_ms)


async def test_query_with_only_stopwords_does_not_crash(search) -> None:
    page = await search.search(req("the and of", mode="keyword"))
    assert page.items == []


async def test_low_similarity_paraphrases_still_return_results_without_an_absolute_floor(search, demo_index) -> None:
    # MiniLM gives this paraphrase only ~0.14 similarity to its best match; an absolute floor returned nothing.
    q = "check that software works before customers see it"
    page = await search.search(req(q, mode="vector", page_size=10))
    assert len(page.items) >= 5
    top = [family_of(demo_index, h) for h in page.items[:5]]
    assert top.count("qa") >= 3, top


async def test_vector_tail_noise_is_cut_relative_to_the_best_match(search) -> None:
    page = await search.search(req("flutter mobile app developer", mode="vector", page_size=50))
    sims = [h.vector_similarity for h in page.items]
    assert sims and sims == sorted(sims, reverse=True)
    assert all(s >= 0.5 * sims[0] for s in sims)


async def test_demo_filter_separates_real_postings_from_demo_listings(search) -> None:
    only_demo = await search.search(req("engineer", demo=True, mode="keyword", page_size=50))
    real = await search.search(req("engineer", demo=False, mode="keyword", page_size=50))
    assert only_demo.items and all(h.job.is_demo for h in only_demo.items)
    assert all(not h.job.is_demo for h in real.items)
