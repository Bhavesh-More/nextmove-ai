import uuid
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field


class BulletSuggestion(BaseModel):
    source_index: int
    suggested_text: str


class TailoringOut(BaseModel):
    suggestions: list[BulletSuggestion]


Decision = Literal["pending", "accepted", "rejected"]


class ChangeOut(BaseModel):
    id: uuid.UUID
    position: int
    section: str
    context: str
    original_text: str
    suggested_text: str
    evidence: dict[str, Any]
    decision: Decision


class DraftOut(BaseModel):
    id: uuid.UUID
    resume_id: uuid.UUID
    job_id: uuid.UUID
    llm_used: bool
    matched_skills: list[str]
    missing_skills: list[str]
    unverified_skills: list[str]
    rejected_claims: list[dict[str, Any]]
    notes: list[str]
    changes: list[ChangeOut]
    created_at: datetime


class DraftList(BaseModel):
    items: list[DraftOut]


class TailorIn(BaseModel):
    job_id: uuid.UUID


class DecisionIn(BaseModel):
    decision: Decision = Field(description="accepted | rejected | pending")
