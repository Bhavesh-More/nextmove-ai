import uuid
from typing import Any

from pydantic import BaseModel, Field

from app.schemas.jobs import JobSummary


class EvidenceOut(BaseModel):
    text: str
    evidence: str


class ExplanationLineOut(BaseModel):
    kind: str
    text: str
    evidence: list[str]


class MatchOut(BaseModel):
    job_id: uuid.UUID
    overall_score: int
    skills_score: int
    experience_score: int
    preference_score: int
    seniority_score: int
    role_score: int
    location_score: int
    work_mode_score: int
    salary_score: int
    matched_skills: list[str]
    missing_skills: list[str]
    unverified_skills: list[str]
    strengths: list[EvidenceOut]
    gaps: list[EvidenceOut]
    uncertainties: list[EvidenceOut]
    excluded: bool
    exclusion_reasons: list[str]
    explanation: list[ExplanationLineOut]


class RecommendationItem(BaseModel):
    job: JobSummary
    match: MatchOut
    retrieval_score: float


class RecommendationPage(BaseModel):
    items: list[RecommendationItem]
    total: int
    page: int
    page_size: int


class PreferenceIn(BaseModel):
    key: str
    value: Any
    explicit: bool = True
    source: str = Field(default="ui", max_length=30)
    confidence: float | None = None


class PreferencesPut(BaseModel):
    preferences: list[PreferenceIn] = Field(max_length=30)


class PreferenceOut(BaseModel):
    key: str
    value: Any
    explicit: bool
    source: str
    confidence: float | None
    created_at: Any
    updated_at: Any


class PreferenceResult(BaseModel):
    key: str
    applied: bool
    reason: str | None = None


class PreferencesResponse(BaseModel):
    items: list[PreferenceOut]


class PreferencesPutResponse(BaseModel):
    results: list[PreferenceResult]
    items: list[PreferenceOut]
