"""Preference-memory accuracy: replays scripted preference updates through the real conflict rule."""

from dataclasses import dataclass
from typing import Any

from app.services.preferences import PreferenceError, should_apply, validate_preference


@dataclass
class MemoryScenario:
    name: str
    # (key, value, explicit, order) applied in list order; later steps are "newer"
    steps: list[tuple[str, Any, bool, int]]
    expected: dict[str, Any]


MEMORY_SCENARIOS: list[MemoryScenario] = [
    MemoryScenario("explicit_beats_inferred", [("work_modes", ["remote"], False, 1), ("work_modes", ["hybrid"], True, 2)], {"work_modes": ["hybrid"]}),
    MemoryScenario("inferred_cannot_override_explicit", [("work_modes", ["hybrid"], True, 1), ("work_modes", ["remote"], False, 2)], {"work_modes": ["hybrid"]}),
    MemoryScenario("newest_explicit_wins", [("salary_min", 800000, True, 1), ("salary_min", 1200000, True, 2)], {"salary_min": 1200000}),
    MemoryScenario("newer_inferred_replaces_older_inferred", [("preferred_roles", ["data analyst"], False, 1), ("preferred_roles", ["ml engineer"], False, 2)], {"preferred_roles": ["ml engineer"]}),
    MemoryScenario("invalid_value_never_stored", [("salary_min", -5, True, 1), ("work_modes", ["moon"], True, 2)], {}),
    MemoryScenario("independent_keys", [("preferred_locations", ["Pune"], True, 1), ("work_modes", ["remote"], True, 2), ("salary_min", 900000, False, 3)], {"preferred_locations": ["Pune"], "work_modes": ["remote"], "salary_min": 900000}),
    MemoryScenario("explicit_list_replaces_not_merges", [("excluded_companies", ["A"], True, 1), ("excluded_companies", ["B"], True, 2)], {"excluded_companies": ["B"]}),
    MemoryScenario("explicit_survives_repeated_inference", [("experience_level", "junior", True, 1), ("experience_level", "senior", False, 2), ("experience_level", "mid", False, 3)], {"experience_level": "junior"}),
]  # fmt: skip


def evaluate_memory(scenarios: list[MemoryScenario] | None = None) -> dict[str, Any]:
    scenarios = MEMORY_SCENARIOS if scenarios is None else scenarios
    failures: list[str] = []
    for sc in scenarios:
        state: dict[str, tuple[Any, bool]] = {}
        for key, value, explicit, _ in sorted(sc.steps, key=lambda s: s[3]):
            try:
                clean = validate_preference(key, value)
            except PreferenceError:
                continue
            existing = state.get(key)
            allowed, _reason = should_apply(existing[1] if existing else None, explicit)
            if allowed:
                state[key] = (clean, explicit)
        if {k: v[0] for k, v in state.items()} != sc.expected:
            failures.append(sc.name)
    n = len(scenarios)
    return {"scenarios": n, "accuracy": (n - len(failures)) / n if n else 1.0, "failures": failures}
