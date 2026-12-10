import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Annotated, Any, Literal, cast

from pydantic import Field, StringConstraints, TypeAdapter, ValidationError
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.models import CareerPreference
from app.ranking.models import PreferenceSet

Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
TextList = Annotated[list[Text], Field(max_length=20)]
WorkModes = list[Literal["remote", "hybrid", "onsite"]]
EmploymentTypes = list[Literal["full_time", "part_time", "contract", "internship", "temporary"]]

_VALIDATORS: dict[str, TypeAdapter[Any]] = {
    "preferred_roles": TypeAdapter(TextList),
    "preferred_locations": TypeAdapter(TextList),
    "work_modes": TypeAdapter(WorkModes),
    "employment_types": TypeAdapter(EmploymentTypes),
    "salary_min": TypeAdapter(Annotated[int, Field(ge=0, le=1_000_000_000)]),
    "experience_level": TypeAdapter(Literal["intern", "entry", "junior", "mid", "senior", "lead"]),
    "industries": TypeAdapter(TextList),
    "skills_to_learn": TypeAdapter(TextList),
    "excluded_companies": TypeAdapter(TextList),
    "excluded_work_modes": TypeAdapter(WorkModes),
    "excluded_locations": TypeAdapter(TextList),
    "excluded_employment_types": TypeAdapter(EmploymentTypes),
    "excluded_keywords": TypeAdapter(TextList),
}
PREFERENCE_KEYS = frozenset(_VALIDATORS)


class PreferenceError(ValueError):
    pass


@dataclass
class ApplyResult:
    applied: bool
    reason: str | None
    preference: CareerPreference


def validate_preference(key: str, value: Any) -> Any:
    adapter = _VALIDATORS.get(key)
    if adapter is None:
        raise PreferenceError(f"Unknown preference key: {key}")
    try:
        return adapter.validate_python(value)
    except ValidationError as exc:
        raise PreferenceError(f"Invalid value for {key}: {exc.errors()[0]['msg']}") from exc


def to_preference_set(prefs: dict[str, CareerPreference]) -> PreferenceSet:
    def lst(k: str) -> tuple[str, ...]:
        return tuple(cast(list[str], prefs[k].value)) if k in prefs else ()

    salary = prefs["salary_min"].value if "salary_min" in prefs else None
    return PreferenceSet(
        preferred_roles=lst("preferred_roles"),
        preferred_locations=lst("preferred_locations"),
        work_modes=lst("work_modes"),
        employment_types=lst("employment_types"),
        salary_min=int(salary) if isinstance(salary, int) else None,
        excluded_companies=lst("excluded_companies"),
        excluded_work_modes=lst("excluded_work_modes"),
        excluded_locations=lst("excluded_locations"),
        excluded_employment_types=lst("excluded_employment_types"),
        excluded_keywords=lst("excluded_keywords"),
    )


def should_apply(existing_explicit: bool | None, new_explicit: bool) -> tuple[bool, str | None]:
    """Conflict rule: explicit beats inferred; otherwise the newest write wins."""
    if existing_explicit and not new_explicit:
        return False, "An explicit user-stated preference takes priority over inferred ones"
    return True, None


class PreferenceService:
    """Structured career memory. Rules: explicit > inferred; among equals the newest write wins."""

    def __init__(self, session_factory: async_sessionmaker[AsyncSession]) -> None:
        self._sf = session_factory

    async def get_all(self, user_id: uuid.UUID) -> dict[str, CareerPreference]:
        async with self._sf() as s:
            rows = (await s.execute(select(CareerPreference).where(CareerPreference.user_id == user_id))).scalars()
            return {r.key: r for r in rows}

    async def apply(
        self,
        user_id: uuid.UUID,
        key: str,
        value: Any,
        *,
        explicit: bool,
        source: str,
        confidence: float | None = None,
        now: datetime | None = None,
    ) -> ApplyResult:
        value = validate_preference(key, value)
        if confidence is not None and not 0.0 <= confidence <= 1.0:
            raise PreferenceError("confidence must be between 0 and 1")
        now = now or datetime.now(UTC)
        async with self._sf() as s:
            row = (
                await s.execute(
                    select(CareerPreference).where(
                        CareerPreference.user_id == user_id, CareerPreference.key == key
                    ).with_for_update()
                )
            ).scalar_one_or_none()  # fmt: skip
            if row is None:
                row = CareerPreference(
                    user_id=user_id, key=key, value=value, explicit=explicit, source=source,
                    confidence=None if explicit else confidence, created_at=now, updated_at=now,
                )  # fmt: skip
                s.add(row)
                await s.commit()
                return ApplyResult(True, None, row)
            allowed, reason = should_apply(row.explicit, explicit)
            if not allowed:
                return ApplyResult(False, reason, row)
            row.value = value
            row.explicit = explicit
            row.source = source
            row.confidence = None if explicit else confidence
            row.updated_at = now
            await s.commit()
            return ApplyResult(True, None, row)
