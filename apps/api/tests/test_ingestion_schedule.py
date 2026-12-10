from app.workers.celery_app import celery_app


def test_scheduled_ingestion_points_at_registered_task() -> None:
    import app.workers.tasks  # noqa: F401  (registers tasks)

    schedule = celery_app.conf.beat_schedule
    assert schedule, "no beat schedule configured"
    for entry in schedule.values():
        assert entry["task"] in celery_app.tasks, entry["task"]
    assert any(e["task"] == "jobs.ingest_demo" for e in schedule.values())
