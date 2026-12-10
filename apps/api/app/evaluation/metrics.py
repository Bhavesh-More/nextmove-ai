"""Ranking metrics. `rels` is the relevance grade of each returned item in rank order."""

import math
from collections.abc import Sequence


def precision_at_k(rels: Sequence[float], k: int) -> float:
    if k <= 0:
        return 0.0
    return sum(1 for r in rels[:k] if r > 0) / k


def recall_at_k(rels: Sequence[float], k: int, total_relevant: int) -> float:
    if total_relevant <= 0:
        return 0.0
    return sum(1 for r in rels[:k] if r > 0) / total_relevant


def mrr(rels: Sequence[float]) -> float:
    for i, r in enumerate(rels):
        if r > 0:
            return 1.0 / (i + 1)
    return 0.0


def _dcg(rels: Sequence[float]) -> float:
    return sum(r / math.log2(i + 2) for i, r in enumerate(rels))


def ndcg_at_k(rels: Sequence[float], k: int, total_relevant: int | None = None) -> float:
    """nDCG with linear gain. Unretrieved relevant items (binary gain 1) are added to the ideal list."""
    ideal = sorted(rels, reverse=True)
    if total_relevant is not None:
        missing = max(0, total_relevant - sum(1 for r in rels if r > 0))
        ideal = sorted([*ideal, *([1.0] * missing)], reverse=True)
    idcg = _dcg(ideal[:k])
    return _dcg(rels[:k]) / idcg if idcg > 0 else 0.0
