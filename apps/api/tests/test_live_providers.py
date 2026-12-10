import httpx
import pytest

from app.ingestion.live import ArbeitnowProvider, RemotiveProvider
from app.ingestion.providers import ProviderError


def _client(handler):  # type: ignore[no-untyped-def]
    return httpx.AsyncClient(transport=httpx.MockTransport(handler))


async def test_remotive_maps_fields_and_keeps_source_url() -> None:
    def handler(req: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "jobs": [
                    {
                        "id": 7,
                        "title": "Backend Engineer",
                        "company_name": "Acme",
                        "description": "<p>Python</p>",
                        "candidate_required_location": "Europe",
                        "job_type": "full_time",
                        "url": "https://remotive.com/remote-jobs/x/7",
                        "publication_date": "2026-01-02T00:00:00",
                    }
                ]
            },
        )

    jobs = await RemotiveProvider(_client(handler), per_category=5).fetch()
    assert len(jobs) == 6  # one row per queried category
    j = jobs[0]
    assert (j.external_id, j.company, j.location, j.employment_type) == ("7", "Acme", "Remote - Europe", "full-time")
    assert j.url == "https://remotive.com/remote-jobs/x/7"


async def test_arbeitnow_marks_remote_and_converts_epoch() -> None:
    def handler(req: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "data": [
                    {
                        "slug": "a-1",
                        "title": "Dev",
                        "company_name": "B",
                        "description": "x",
                        "remote": True,
                        "location": "Berlin",
                        "job_types": ["full time"],
                        "url": "https://www.arbeitnow.com/jobs/a-1",
                        "created_at": 1760000000,
                    }
                ]
            },
        )

    jobs = await ArbeitnowProvider(_client(handler), pages=1).fetch()
    assert jobs[0].location == "Remote - Berlin" and jobs[0].posted_at and jobs[0].posted_at.startswith("2025")


async def test_http_failure_aborts_with_provider_error() -> None:
    with pytest.raises(ProviderError):
        await RemotiveProvider(_client(lambda r: httpx.Response(503)), per_category=1).fetch()


async def test_tech_filter_drops_non_tech_postings() -> None:
    from app.ingestion.live import TechRelevantOnly

    class Fake:
        async def fetch(self):  # type: ignore[no-untyped-def]
            from app.ingestion.providers import RawJob

            return [
                RawJob(title="Barista", description="Make coffee"),
                RawJob(
                    title="Dev",
                    description="We are looking for a developer to join our team. You will work with Python and Docker in the cloud.",
                ),
            ]

    out = await TechRelevantOnly(Fake()).fetch()
    assert [r.title for r in out] == ["Dev"]


def test_language_vote_rejects_german_postings_and_the_ts_false_positive() -> None:
    from app.ingestion.live import looks_english
    from app.ingestion.skills_vocab import find_skills

    german = "Wir suchen eine Person für unser Team. Sie arbeiten mit der Gebäudetechnik und den Kunden im Auftrag, TS oder FH"
    assert not looks_english(german)
    assert "typescript" not in find_skills(german)  # "TS" is a German abbreviation here, not TypeScript
    assert looks_english("You will work with our team to build the API for your customers. We are hiring in Berlin.")
