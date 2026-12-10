import uuid
from dataclasses import dataclass, field


@dataclass(frozen=True)
class CandidateFacts:
    skills: frozenset[str]  # canonical, user-confirmed (profile skills)
    evidence_text: str  # resume/experience/project text; mentions here are *unverified* skills
    experience_level: str | None
    interests: tuple[str, ...] = ()
    location: str | None = None


@dataclass(frozen=True)
class PreferenceSet:
    preferred_roles: tuple[str, ...] = ()
    preferred_locations: tuple[str, ...] = ()
    work_modes: tuple[str, ...] = ()
    employment_types: tuple[str, ...] = ()
    salary_min: int | None = None
    # hard dealbreakers
    excluded_companies: tuple[str, ...] = ()
    excluded_work_modes: tuple[str, ...] = ()
    excluded_locations: tuple[str, ...] = ()
    excluded_employment_types: tuple[str, ...] = ()
    excluded_keywords: tuple[str, ...] = ()


@dataclass(frozen=True)
class JobFacts:
    id: uuid.UUID
    title: str
    company: str
    description: str
    city: str | None
    country: str | None
    work_mode: str
    employment_type: str
    seniority: str | None
    experience_min_years: int | None
    experience_max_years: int | None
    salary_min: int | None
    salary_max: int | None
    required_skills: tuple[str, ...]
    preferred_skills: tuple[str, ...]
    status: str


@dataclass(frozen=True)
class Evidence:
    text: str
    evidence: str  # where the claim comes from, e.g. "job.required_skills: docker"


@dataclass
class MatchResult:
    overall_score: int
    skills_score: int
    experience_score: int
    preference_score: int
    seniority_score: int
    role_score: int
    location_score: int
    work_mode_score: int
    salary_score: int
    matched_skills: list[str] = field(default_factory=list)
    missing_skills: list[str] = field(default_factory=list)
    unverified_skills: list[str] = field(default_factory=list)
    matched_preferred: list[str] = field(default_factory=list)
    missing_preferred: list[str] = field(default_factory=list)
    strengths: list[Evidence] = field(default_factory=list)
    gaps: list[Evidence] = field(default_factory=list)
    uncertainties: list[Evidence] = field(default_factory=list)
    excluded: bool = False
    exclusion_reasons: list[str] = field(default_factory=list)
