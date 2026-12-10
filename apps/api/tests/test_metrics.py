import math

import pytest

from app.evaluation.metrics import mrr, ndcg_at_k, precision_at_k, recall_at_k


def test_precision_at_k() -> None:
    assert precision_at_k([1, 0, 1, 0], 2) == 0.5
    assert precision_at_k([1, 1], 5) == 0.4  # missing ranks count as non-relevant
    assert precision_at_k([], 3) == 0.0


def test_recall_at_k() -> None:
    assert recall_at_k([1, 0, 1], 3, total_relevant=4) == 0.5
    assert recall_at_k([0, 0], 2, total_relevant=0) == 0.0


def test_mrr() -> None:
    assert mrr([0, 0, 1]) == pytest.approx(1 / 3)
    assert mrr([1]) == 1.0
    assert mrr([0, 0]) == 0.0


def test_ndcg_known_values() -> None:
    # rels [3,2,0,1] vs ideal [3,2,1,0]
    dcg = 3 / math.log2(2) + 2 / math.log2(3) + 0 + 1 / math.log2(5)
    idcg = 3 / math.log2(2) + 2 / math.log2(3) + 1 / math.log2(4)
    assert ndcg_at_k([3, 2, 0, 1], 4) == pytest.approx(dcg / idcg)
    assert ndcg_at_k([1, 1, 0], 3, total_relevant=2) == pytest.approx(1.0)
    assert ndcg_at_k([0, 0], 2) == 0.0


def test_ndcg_penalises_unretrieved_relevant_items() -> None:
    assert ndcg_at_k([1, 0, 0], 3, total_relevant=3) < 1.0


def test_ndcg_with_explicit_ideal_list() -> None:
    # retrieved [1,0,2], judged universe contains grades [3,2,1,0,0]
    dcg = 1 / math.log2(2) + 0 + 2 / math.log2(4)
    idcg = 3 / math.log2(2) + 2 / math.log2(3) + 1 / math.log2(4)
    assert ndcg_at_k([1, 0, 2], 3, ideal=[3, 2, 1, 0, 0]) == pytest.approx(dcg / idcg)
