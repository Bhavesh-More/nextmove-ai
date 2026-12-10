import re
import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

EmploymentType = Literal["full_time", "part_time", "contract", "internship", "temporary", "unknown"]
WorkMode = Literal["remote", "hybrid", "onsite", "unknown"]
SearchMode = Literal["keyword", "vector", "hybrid"]
SortOrder = Literal["relevance", "newest"]

_HEADER = re.compile(r"^\[DEMONSTRATION LISTING[^\]]*\]\s*", re.IGNORECASE)
_HEADINGS = re.compile(
    r"^(about( us| the (role|job|team|company))?|responsibilities|requirements?|qualifications?|"
    r"nice to have|preferred( qualifications| skills)?|benefits|perks|what you('|’)ll (do|need)|"
    r"what we offer|must have|bonus( points)?|good to have)\s*:?$",
    re.IGNORECASE,
)


def make_snippet(description: str, limit: int = 170) -> str:
    """One readable line for list views: first real sentence, never headings/bullets/banners, cut on a word boundary."""
    text = _HEADER.sub("", description or "")
    lines = [" ".join(ln.split()) for ln in text.splitlines()]
    lines = [ln for ln in lines if ln and not _HEADINGS.match(ln)]
    prose = next((ln for ln in lines if not ln.startswith(("-", "•", "*"))), None)
    chosen = prose if prose is not None else next((ln.lstrip("-•* ").strip() for ln in lines), "")
    if not chosen:
        return ""
    first = re.split(r"(?<=[.!?])\s+", chosen, maxsplit=1)[0]
    if len(first) <= limit:
        return first
    cut = first[:limit].rsplit(" ", 1)[0].rstrip(" ,;:-")
    return cut + "…"


class SearchFilters(BaseModel):
    role: str | None = Field(default=None, max_length=100)
    location: str | None = Field(default=None, max_length=100)
    employment_type: list[EmploymentType] = Field(default_factory=list)
    work_mode: list[WorkMode] = Field(default_factory=list)
    experience_years: int | None = Field(default=None, ge=0, le=60)
    salary_min: int | None = Field(default=None, ge=0)
    skills: list[str] = Field(default_factory=list, max_length=20)
    posted_within_days: int | None = Field(default=None, ge=1, le=3650)
    demo: bool | None = Field(default=None, description="true = demo listings only, false = real postings only")


class SearchRequest(BaseModel):
    query: str | None = Field(default=None, max_length=500)
    filters: SearchFilters = Field(default_factory=SearchFilters)
    mode: SearchMode = "hybrid"
    sort: SortOrder = "relevance"
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=10, ge=1, le=50)
    rerank: bool = False
    rerank_top_n: int = Field(default=30, ge=1, le=100)

    @field_validator("query")
    @classmethod
    def _blank_to_none(cls, v: str | None) -> str | None:
        v = (v or "").strip()
        return v or None


class JobSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    external_id: str
    title: str
    company: str
    location_raw: str | None
    city: str | None
    country: str | None
    work_mode: str
    employment_type: str
    seniority: str | None
    experience_min_years: int | None
    experience_max_years: int | None
    salary_min: int | None
    salary_max: int | None
    salary_currency: str | None
    required_skills: list[str]
    preferred_skills: list[str]
    url: str | None
    posted_at: datetime | None
    first_seen_at: datetime
    is_demo: bool
    status: str
    snippet: str = ""

    @classmethod
    def from_job(cls, job: object) -> "JobSummary":
        summary = cls.model_validate(job)
        summary.snippet = make_snippet(getattr(job, "description", ""))
        return summary


class JobDetail(JobSummary):
    description: str

    @classmethod
    def from_job(cls, job: object) -> "JobDetail":
        base = JobSummary.from_job(job)
        return cls(**base.model_dump(), description=getattr(job, "description"))  # noqa: B009


class SearchHit(BaseModel):
    job: JobSummary
    score: float
    keyword_rank: int | None = None
    vector_rank: int | None = None
    vector_similarity: float | None = None


class SearchPage(BaseModel):
    items: list[SearchHit]
    total: int
    page: int
    page_size: int
    mode: str
    latency_ms: float
    timings_ms: dict[str, float]


class JobListItem(JobSummary):
    score: float
    match_score: int | None = None
    excluded: bool = False
    keyword_rank: int | None = None
    vector_rank: int | None = None


class JobListResponse(BaseModel):
    items: list[JobListItem]
    total: int
    page: int
    page_size: int
    mode: str
    latency_ms: float
