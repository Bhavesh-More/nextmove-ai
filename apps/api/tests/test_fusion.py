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
