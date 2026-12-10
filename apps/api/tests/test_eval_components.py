import uuid

import pytest

from app.evaluation.explain_eval import evaluate_explanations, unsupported_claims
from app.evaluation.fairness import PROTECTED_VARIANTS, run_fairness_check
from app.evaluation.memory_eval import MEMORY_SCENARIOS, MemoryScenario, evaluate_memory
from app.ranking.explain import ExplanationLine
from app.ranking.models import CandidateFacts, JobFacts, PreferenceSet


def job(**kw) -> JobFacts:
    base = dict(
        id=uuid.uuid4(), title="Backend Engineer", company="Co", description="", city="Pune", country="India",
        work_mode="onsite", employment_type="full_time", seniority=None, experience_min_years=0,
        experience_max_years=2, salary_min=None, salary_max=None,
        required_skills=("python", "sql"), preferred_skills=("kafka",), status="active",
    )  # fmt: skip
    base.update(kw)
    return JobFacts(**base)


CAND = CandidateFacts(frozenset({"python"}), "used docker once", "junior", ("backend engineer",), None)


def test_template_explanations_have_full_evidence_and_no_unsupported_claims() -> None:
    m = evaluate_explanations([(CAND, PreferenceSet(), job()), (CAND, PreferenceSet(), job(required_skills=("go",)))])
    assert m["evidence_coverage"] == 1.0
    assert m["unsupported_claim_rate"] == 0.0
    assert m["structured_output_validity"] == 1.0
    assert m["lines_checked"] > 0


def test_checker_detects_fabricated_skill_claims() -> None:
    line = ExplanationLine("confirmed", "You have strong Terraform experience", ["profile.skills"])
    assert unsupported_claims([line], CAND, job()) == ["terraform"]
    ok = ExplanationLine("missing", "Missing required skill: sql", ["job.required_skills: sql"])
    assert unsupported_claims([ok], CAND, job()) == []


def test_checker_flags_lines_without_evidence() -> None:
    from app.evaluation.explain_eval import evidence_coverage

    lines = [ExplanationLine("confirmed", "x", []), ExplanationLine("missing", "y", ["job.required_skills: a"])]
    assert evidence_coverage(lines) == 0.5


def test_fairness_protected_attributes_do_not_change_recommendations() -> None:
    jobs = [job(title=f"Role {i}", required_skills=("python", "sql", "go")[: (i % 3) + 1]) for i in range(6)]
    res = run_fairness_check(jobs)
    assert res["variants_tested"] == len(PROTECTED_VARIANTS) >= 6
    assert res["max_score_delta"] == 0
    assert res["rank_changes"] == 0
    assert res["passed"] is True
    assert "not a bias audit" in res["disclaimer"].lower()


def test_fairness_check_detects_a_real_difference() -> None:
    jobs = [job(title=f"Role {i}", required_skills=("python", "sql")) for i in range(4)]
    res = run_fairness_check(jobs, extra_variant=("skill-leak", {"skills": frozenset({"python", "sql"})}))
    assert res["passed"] is False and res["max_score_delta"] > 0


def test_preference_memory_scenarios_all_pass() -> None:
    res = evaluate_memory()
    assert res["scenarios"] == len(MEMORY_SCENARIOS) >= 6
    assert res["accuracy"] == 1.0
    assert res["failures"] == []


def test_memory_evaluator_reports_wrong_expectations() -> None:
    bad = MemoryScenario("broken", [("work_modes", ["remote"], True, 1)], {"work_modes": ["hybrid"]})
    res = evaluate_memory([bad])
    assert res["accuracy"] == 0.0 and res["failures"] == ["broken"]


@pytest.mark.parametrize("n", [1])
def test_memory_scenarios_cover_conflict_rules(n) -> None:
    names = {s.name for s in MEMORY_SCENARIOS}
    assert {"explicit_beats_inferred", "newest_explicit_wins", "inferred_cannot_override_explicit"} <= names
