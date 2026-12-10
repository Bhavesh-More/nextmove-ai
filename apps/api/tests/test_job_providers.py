import json

import pytest

from app.ingestion.providers import CsvJobProvider, JsonJobProvider, ProviderError


async def test_json_provider_list_and_wrapped() -> None:
    rows = [{"id": "1", "title": "A", "company": "C", "description": "d", "skills": ["x", "y"]}]
    for payload in (rows, {"jobs": rows}):
        jobs = await JsonJobProvider(json.dumps(payload)).fetch()
        assert jobs[0].external_id == "1"
        assert jobs[0].skills == ["x", "y"]


async def test_json_provider_rejects_invalid_json() -> None:
    with pytest.raises(ProviderError):
        await JsonJobProvider("{not json").fetch()


async def test_json_provider_rejects_wrong_shape() -> None:
    with pytest.raises(ProviderError):
        await JsonJobProvider(json.dumps({"nope": 1})).fetch()


async def test_csv_provider_maps_columns() -> None:
    csv_text = (
        "id,title,company,description,location,type,experience,url,skills\n"
        '7,Dev,Co,"desc, with comma",Pune,Full-time,2-4 years,https://x.test/7,python;sql\n'
    )
    (job,) = await CsvJobProvider(csv_text).fetch()
    assert job.external_id == "7"
    assert job.description == "desc, with comma"
    assert job.employment_type == "Full-time"
    assert job.skills == ["python", "sql"]


async def test_csv_provider_requires_core_columns() -> None:
    with pytest.raises(ProviderError, match="title"):
        await CsvJobProvider("company,description\nA,b\n").fetch()
