import pytest

from app.tailoring.validation import find_violations

ORIGINAL = "Built REST endpoints with FastAPI and PostgreSQL, serving 2 internal teams"


def test_pure_rewording_with_same_facts_is_accepted() -> None:
    new = "Developed REST endpoints using FastAPI and PostgreSQL for 2 internal teams"
    assert find_violations(ORIGINAL, new) == []


@pytest.mark.parametrize(
    ("suggestion", "kind"),
    [
        ("Built REST endpoints with FastAPI and PostgreSQL, cutting latency by 40%", "number"),
        ("Built REST endpoints with FastAPI and PostgreSQL, serving 50 internal teams", "number"),
        ("Built REST endpoints with FastAPI, PostgreSQL and Kubernetes, serving 2 internal teams", "skill"),
        ("Built REST endpoints with FastAPI and PostgreSQL at Google, serving 2 internal teams", "proper_noun"),
        (
            "Built REST endpoints with FastAPI and PostgreSQL, serving 2 internal teams. " + "Extra detail. " * 20,
            "length",
        ),
        ("", "empty"),
    ],
)
def test_unsupported_claims_are_flagged(suggestion: str, kind: str) -> None:
    kinds = {v.kind for v in find_violations(ORIGINAL, suggestion)}
    assert kind in kinds, kinds


def test_skill_in_profile_but_not_in_bullet_is_still_unsupported() -> None:
    # Docker may be a real skill of the candidate, but this bullet is not evidence that it was used here.
    kinds = {
        v.kind
        for v in find_violations(
            ORIGINAL, "Built REST endpoints with FastAPI, PostgreSQL and Docker, serving 2 internal teams"
        )
    }
    assert "skill" in kinds


def test_numbers_formatting_variants_are_compared_by_value() -> None:
    assert find_violations("Reduced load time by 30%", "Cut load time by 30%") == []
    assert {v.kind for v in find_violations("Reduced load time by 30%", "Cut load time by 3%")} == {"number"}


def test_job_keywords_cannot_smuggle_in_via_new_capitalised_words() -> None:
    kinds = {
        v.kind for v in find_violations("Wrote unit tests for billing", "Wrote unit tests for billing using Selenium")
    }
    assert kinds & {"skill", "proper_noun"}
