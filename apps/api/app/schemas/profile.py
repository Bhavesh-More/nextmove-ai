import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

ExperienceLevel = Literal["intern", "entry", "junior", "mid", "senior", "lead"]


class SkillIn(BaseModel):
    name: str = Field(min_length=1, max_length=100)


class SkillOut(SkillIn):
    model_config = ConfigDict(from_attributes=True)
    source: str


class ExperienceIn(BaseModel):
    company: str = Field(min_length=1, max_length=200)
    title: str = Field(min_length=1, max_length=200)
    dates: str | None = Field(default=None, max_length=100)
    description: str = Field(default="", max_length=5000)


class EducationIn(BaseModel):
    institution: str = Field(min_length=1, max_length=200)
    degree: str = Field(default="", max_length=200)
    dates: str | None = Field(default=None, max_length=100)


class ProfileIn(BaseModel):
    headline: str | None = Field(default=None, max_length=300)
    summary: str | None = Field(default=None, max_length=5000)
    location: str | None = Field(default=None, max_length=200)
    experience_level: ExperienceLevel | None = None
    career_interests: list[str] = Field(default_factory=list, max_length=50)
    skills: list[SkillIn] = Field(default_factory=list, max_length=200)
    experience: list[ExperienceIn] = Field(default_factory=list, max_length=50)
    education: list[EducationIn] = Field(default_factory=list, max_length=20)
    certifications: list[str] = Field(default_factory=list, max_length=50)
    projects: list[str] = Field(default_factory=list, max_length=50)


class ExperienceOut(ExperienceIn):
    model_config = ConfigDict(from_attributes=True)


class EducationOut(EducationIn):
    model_config = ConfigDict(from_attributes=True)


class ProfileOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    headline: str | None
    summary: str | None
    location: str | None
    experience_level: str | None
    career_interests: list[str]
    skills: list[SkillOut]
    experience: list[ExperienceOut]
    education: list[EducationOut]
    certifications: list[str]
    projects: list[str]


class ResumeOut(BaseModel):
    id: uuid.UUID
    filename: str
    status: str
    error: str | None
    size_bytes: int
    fact_count: int
    created_at: datetime


class ResumeList(BaseModel):
    items: list[ResumeOut]
