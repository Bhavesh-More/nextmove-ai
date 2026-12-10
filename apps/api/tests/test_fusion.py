import uuid

from app.retrieval.fusion import reciprocal_rank_fusion


def ids(n: int) -> list[uuid.UUID]:
    return [uuid.UUID(int=i + 1) for i in range(n)]


def test_rrf_orders_by_combined_reciprocal_rank() -> None:
    a, b, c, d = ids(4)
    fused = reciprocal_rank_fusion({"kw": [a, b, c], "vec": [c, a, d]}, k=60)
    assert [i for i, _ in fused] == [a, c, b, d]
    scores = dict(fused)
    assert abs(scores[a] - (1 / 61 + 1 / 62)) < 1e-12
    assert abs(scores[b] - 1 / 62) < 1e-12


def test_rrf_deduplicates_and_handles_empty() -> None:
    a, b = ids(2)
    fused = reciprocal_rank_fusion({"kw": [a, b], "vec": [b, a]})
    assert sorted(i for i, _ in fused) == sorted([a, b])
    assert reciprocal_rank_fusion({"kw": [], "vec": []}) == []


def test_rrf_item_in_only_one_list_still_ranked() -> None:
    a, b = ids(2)
    fused = reciprocal_rank_fusion({"kw": [a], "vec": [b]})
    assert {i for i, _ in fused} == {a, b}


def test_weighted_rrf_lets_a_stronger_retriever_dominate() -> None:
    a, b, c = ids(3)
    # c is ranked by both retrievers; b is vector's #1 and a is keyword's #1 (down-weighted)
    fused = reciprocal_rank_fusion({"kw": [a, c], "vec": [b, c]}, weights={"kw": 0.5, "vec": 1.0})
    assert [i for i, _ in fused] == [c, b, a]  # agreement > vector's top pick > keyword's top pick
    scores = dict(fused)
    assert abs(scores[b] - 1 / 61) < 1e-12
    assert abs(scores[a] - 0.5 / 61) < 1e-12
    assert scores[c] > scores[a]  # agreement between both retrievers still beats a single weak vote


def test_unlisted_retrievers_default_to_weight_one() -> None:
    a, b = ids(2)
    fused = reciprocal_rank_fusion({"kw": [a], "vec": [b]}, weights={"kw": 0.5})
    scores = dict(fused)
    assert abs(scores[a] - 0.5 / 61) < 1e-12 and abs(scores[b] - 1 / 61) < 1e-12
