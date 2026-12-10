"""Real job feeds from public, no-auth APIs (Remotive, Arbeitnow).

Each posting keeps its original URL so the UI can link back to the source. These feeds are third-party data:
descriptions are cleaned to text and never interpreted as instructions.
"""

import re
from datetime import UTC, datetime
from typing import Any

import httpx

from app.ingestion.providers import JobProvider, ProviderError, RawJob

REMOTIVE_URL = "https://remotive.com/api/remote-jobs"
REMOTIVE_CATEGORIES = ("software-dev", "data", "devops", "qa", "design", "product")
ARBEITNOW_URL = "https://www.arbeitnow.com/api/job-board-api"
TIMEOUT = httpx.Timeout(20.0, connect=8.0)
USER_AGENT = "nextmove-ai-job-sync/1.0"

REMOTIVE_SOURCE = "remotive"
ARBEITNOW_SOURCE = "arbeitnow"
REMOTIVE_TERMS = "Remotive public API. Postings link back to remotive.com; not redistributed to third-party boards."
ARBEITNOW_TERMS = "Arbeitnow public job board API. Postings link back to arbeitnow.com."


def _s(v: Any) -> str | None:
    return str(v).strip() if v not in (None, "") else None


def _remotive_location(region: str | None) -> str:
    return f"Remote - {region}" if region else "Remote"


def _epoch_iso(v: Any) -> str | None:
    try:
        return datetime.fromtimestamp(int(v), tz=UTC).isoformat()
    except (TypeError, ValueError, OSError):
        return None


class RemotiveProvider:
    def __init__(self, client: httpx.AsyncClient | None = None, per_category: int = 60) -> None:
        self._client = client
        self._limit = per_category

    async def fetch(self) -> list[RawJob]:
        own = self._client is None
        client = self._client or httpx.AsyncClient(timeout=TIMEOUT, headers={"User-Agent": USER_AGENT})
        try:
            jobs: list[RawJob] = []
            for cat in REMOTIVE_CATEGORIES:
                try:
                    r = await client.get(REMOTIVE_URL, params={"category": cat, "limit": self._limit})
                    r.raise_for_status()
                    rows = r.json().get("jobs", [])
                except (httpx.HTTPError, ValueError) as exc:
                    raise ProviderError(f"Remotive fetch failed: {type(exc).__name__}") from exc
                for row in rows:
                    jobs.append(
                        RawJob(
                            external_id=_s(row.get("id")),
                            title=_s(row.get("title")),
                            company=_s(row.get("company_name")),
                            description=_s(row.get("description")),
                            location=_remotive_location(_s(row.get("candidate_required_location"))),
                            employment_type=(_s(row.get("job_type")) or "").replace("_", "-") or None,
                            url=_s(row.get("url")),
                            posted_at=_s(row.get("publication_date")),
                        )
                    )
            return jobs
        finally:
            if own:
                await client.aclose()


class ArbeitnowProvider:
    def __init__(self, client: httpx.AsyncClient | None = None, pages: int = 5) -> None:
        self._client = client
        self._pages = pages

    async def fetch(self) -> list[RawJob]:
        own = self._client is None
        client = self._client or httpx.AsyncClient(timeout=TIMEOUT, headers={"User-Agent": USER_AGENT})
        try:
            jobs: list[RawJob] = []
            for page in range(1, self._pages + 1):
                try:
                    r = await client.get(ARBEITNOW_URL, params={"page": page})
                    r.raise_for_status()
                    rows = r.json().get("data", [])
                except (httpx.HTTPError, ValueError) as exc:
                    raise ProviderError(f"Arbeitnow fetch failed: {type(exc).__name__}") from exc
                for row in rows:
                    where = _s(row.get("location"))
                    types = [str(t) for t in row.get("job_types") or []]
                    jobs.append(
                        RawJob(
                            external_id=_s(row.get("slug")),
                            title=_s(row.get("title")),
                            company=_s(row.get("company_name")),
                            description=_s(row.get("description")),
                            location=f"Remote - {where}" if row.get("remote") else where,
                            employment_type=types[0] if types else None,
                            url=_s(row.get("url")),
                            posted_at=_epoch_iso(row.get("created_at")),
                        )
                    )
            return jobs
        finally:
            if own:
                await client.aclose()


_EN = {"the", "and", "you", "our", "with", "will", "for", "are", "your", "team", "experience", "work", "to", "of", "in"}
_DE = {"und", "der", "die", "das", "mit", "für", "wir", "sie", "ein", "eine", "von", "den", "zu", "im", "auf", "oder"}


def looks_english(text: str) -> bool:
    """Cheap stopword vote: the feeds mix languages, and our skill extraction and advice are English-only."""
    words = re.findall(r"[a-zäöüß]+", text.lower())
    en = sum(w in _EN for w in words)
    de = sum(w in _DE for w in words)
    return en >= 5 and en > 1.5 * de


class TechRelevantOnly:
    """Keeps English postings that name at least two skills from our vocabulary (the feeds carry other roles too)."""

    def __init__(self, inner: JobProvider) -> None:
        self._inner = inner

    async def fetch(self) -> list[RawJob]:
        from app.ingestion.skills_vocab import find_skills

        rows = await self._inner.fetch()
        return [
            r
            for r in rows
            if len(find_skills(f"{r.title or ''}\n{r.description or ''}")) >= 2 and looks_english(r.description or "")
        ]
