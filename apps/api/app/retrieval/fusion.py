import uuid
from collections.abc import Mapping, Sequence


def reciprocal_rank_fusion(
    rankings: Mapping[str, Sequence[uuid.UUID]], k: int = 60
) -> list[tuple[uuid.UUID, float]]:
    """Reciprocal Rank Fusion (Cormack et al., 2009): score(d) = sum_r 1 / (k + rank_r(d)).

    Rank-based, so it needs no score normalisation between BM25-style and cosine scores.
    k=60 is the standard damping constant. Ties break on first appearance for determinism.
    """
    scores: dict[uuid.UUID, float] = {}
    order: dict[uuid.UUID, int] = {}
    for ranking in rankings.values():
        for rank, item in enumerate(ranking, start=1):
            scores[item] = scores.get(item, 0.0) + 1.0 / (k + rank)
            order.setdefault(item, len(order))
    return sorted(scores.items(), key=lambda kv: (-kv[1], order[kv[0]]))
