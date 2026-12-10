import csv
import io
import json
from dataclasses import dataclass
from typing import Any, Protocol

MAX_ROWS = 5000


class ProviderError(Exception):
    """The feed could not be fetched or understood. Ingestion aborts without expiring anything."""


@dataclass
class RawJob:
    external_id: str | None = None
    title: str | None = None
    company: str | None = None
    description: str | None = None
    location: str | None = None
    employment_type: str | None = None
    experience: str | None = None
    url: str | None = None
    posted_at: str | None = None
    expires_at: str | None = None
    salary_min: str | None = None
    salary_max: str | None = None
    salary_currency: str | None = None
    skills: list[str] | None = None


class JobProvider(Protocol):
    async def fetch(self) -> list[RawJob]: ...


_ALIASES = {
    "external_id": ("external_id", "id", "job_id"),
    "title": ("title",),
    "company": ("company",),
    "description": ("description",),
    "location": ("location",),
    "employment_type": ("employment_type", "type"),
    "experience": ("experience", "experience_required"),
    "url": ("url", "apply_url"),
    "posted_at": ("posted_at", "date_posted"),
    "expires_at": ("expires_at",),
    "salary_min": ("salary_min",),
    "salary_max": ("salary_max",),
    "salary_currency": ("salary_currency", "currency"),
}


def _str(v: Any) -> str | None:
    if v is None or v == "":
        return None
    return str(v).strip()


def _skills(v: Any) -> list[str] | None:
    if v is None or v == "":
        return None
    if isinstance(v, list):
        return [str(x).strip() for x in v if str(x).strip()]
    return [p.strip() for p in str(v).replace(",", ";").split(";") if p.strip()]


def _to_raw(row: dict[str, Any]) -> RawJob:
    kwargs: dict[str, Any] = {}
    for field_name, keys in _ALIASES.items():
        for k in keys:
            if k in row and _str(row[k]) is not None:
                kwargs[field_name] = _str(row[k])
                break
    kwargs["skills"] = _skills(row.get("skills"))
    return RawJob(**kwargs)


class JsonJobProvider:
    def __init__(self, data: str | bytes) -> None:
        self._data = data

    async def fetch(self) -> list[RawJob]:
        try:
            payload = json.loads(self._data)
        except (json.JSONDecodeError, UnicodeDecodeError) as exc:
            raise ProviderError(f"Invalid JSON: {exc}") from exc
        rows = payload.get("jobs") if isinstance(payload, dict) else payload
        if not isinstance(rows, list) or not all(isinstance(r, dict) for r in rows):
            raise ProviderError("JSON must be a list of job objects or {'jobs': [...]}")
        if len(rows) > MAX_ROWS:
            raise ProviderError(f"Too many rows (max {MAX_ROWS})")
        return [_to_raw(r) for r in rows]


class CsvJobProvider:
    REQUIRED = ("title", "company", "description")

    def __init__(self, data: str | bytes) -> None:
        self._data = data

    async def fetch(self) -> list[RawJob]:
        text = self._data.decode("utf-8-sig") if isinstance(self._data, bytes) else self._data
        reader = csv.DictReader(io.StringIO(text))
        headers = [h.strip().lower() for h in (reader.fieldnames or [])]
        for col in self.REQUIRED:
            if col not in headers:
                raise ProviderError(f"CSV is missing required column: {col}")
        rows = []
        for i, row in enumerate(reader):
            if i >= MAX_ROWS:
                raise ProviderError(f"Too many rows (max {MAX_ROWS})")
            rows.append({(k or "").strip().lower(): v for k, v in row.items()})
        return [_to_raw(r) for r in rows]
