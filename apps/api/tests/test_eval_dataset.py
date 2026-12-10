import json

from app.evaluation.dataset import BenchmarkDataset, load_benchmark


def test_dataset_loads_and_is_honestly_labelled() -> None:
    ds = load_benchmark()
    assert ds.version == "benchmark_v1"
    assert len(ds.personas) >= 20
    assert "not human-reviewed" in ds.notice.lower() or "nothing here is human-reviewed" in ds.notice.lower()
    stats = ds.stats()
    assert stats["human_reviewed_pairs"] == 0
    assert stats["judged_pairs"] == len(ds.personas) * stats["jobs"]
    assert stats["judged_pairs"] >= 200  # size target met by volume; label quality is NOT human


def test_relevance_grades_follow_documented_rule() -> None:
    ds = load_benchmark()
    assert ds.grade("backend", "backend") == 3
    assert ds.grade("backend", "fullstack") == 2
    assert ds.grade("backend", "devops") == 1
    assert ds.grade("backend", "designer") == 0
    assert ds.grade("designer", "backend") == 0  # rule is directional as documented


def test_every_job_family_is_labelled_and_ids_unique() -> None:
    ds = load_benchmark()
    assert len({p.id for p in ds.personas}) == len(ds.personas)
    assert set(ds.job_family.values()) <= set(ds.families)
    assert isinstance(ds, BenchmarkDataset) and json.dumps(ds.stats())
