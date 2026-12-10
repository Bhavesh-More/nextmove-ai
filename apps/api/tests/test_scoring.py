import itertools
import uuid

import pytest

from app.ranking.explain import explain
from app.ranking.models import CandidateFacts, JobFacts, PreferenceSet
from app.ranking.scoring import score_match


def cand(**kw) -> CandidateFacts:
    base = dict(skills=frozenset({"python"}), evidence_text="", experience_level="mid", interests=(), location=None)
    base.update(kw)
    return CandidateFacts(**base)


def job(**kw) -> JobFacts:
    base = dict(
        id=uuid.uuid4(), title="Backend Engineer", company="Acme", description="", city="Pune",
        country="India", work_mode="onsite", employment_type="full_time", seniority=None,
        experience_min_years=None, experience_max_years=None, salary_min=None, salary_max=None,
        required_skills=("python",), preferred_skills=(), status="active",
    )  # fmt: skip
    base.update(kw)
    return JobFacts(**base)


NO_PREFS = PreferenceSet()


# ---- skills ---------------------------------------------------------------------------------
def test_all_required_skills_matched_scores_100() -> None:
    r = score_match(cand(skills=frozenset({"python", "sql"})), NO_PREFS, job(required_skills=("python", "sql")))
    assert r.skills_score == 100
    assert r.matched_skills == ["python", "sql"]
    assert r.missing_skills == []


def test_half_required_matched() -> None:
    r = score_match(cand(), NO_PREFS, job(required_skills=("python", "go")))
    assert r.skills_score == 50
    assert r.missing_skills == ["go"]


def test_preferred_skills_weighted_25_percent() -> None:
    r = score_match(cand(), NO_PREFS, job(required_skills=("python",), preferred_skills=("kafka",)))
    assert r.skills_score == 75  # 0.75*100 + 0.25*0


def test_unverified_skill_gets_partial_credit_and_is_not_a_gap() -> None:
    c = cand(evidence_text="built an api and deployed with docker on a vps")
    r = score_match(c, NO_PREFS, job(required_skills=("python", "docker")))
    assert r.skills_score == 75  # (1 + 0.5) / 2
    assert r.unverified_skills == ["docker"]
    assert r.missing_skills == []
    assert not any("docker" in g.text for g in r.gaps)
    assert any("docker" in u.text for u in r.uncertainties)


def test_evidence_matching_uses_word_boundaries() -> None:
    c = cand(evidence_text="I like javascript a lot")
    r = score_match(c, NO_PREFS, job(required_skills=("python", "java")))
    assert r.unverified_skills == [] and r.missing_skills == ["java"]


def test_job_without_required_skills_is_neutral_with_uncertainty() -> None:
    r = score_match(cand(), NO_PREFS, job(required_skills=()))
    assert r.skills_score == 50
    assert r.uncertainties


def test_empty_candidate_profile_scores_low_but_not_crash() -> None:
    r = score_match(cand(skills=frozenset(), experience_level=None), NO_PREFS, job(required_skills=("python", "sql")))
    assert r.skills_score == 0
    assert r.overall_score < 40
    assert any("experience level" in u.text.lower() for u in r.uncertainties)


# ---- experience / seniority ---------------------------------------------------------------
@pytest.mark.parametrize(
    ("level", "jmin", "jmax", "expected"),
    [
        ("mid", 2, 4, 100),  # 3y inside range
        ("entry", 2, 4, 50),  # 0y, 2 years short -> 100-25*2
        ("junior", 2, 4, 75),
        ("senior", 2, 4, 80),  # 6y, 2 over max -> 100-10*2
        ("mid", None, None, 70),  # unknown job requirement
        (None, 2, 4, 60),  # unknown candidate level
    ],
)
def test_experience_score(level, jmin, jmax, expected) -> None:
    r = score_match(cand(experience_level=level), NO_PREFS, job(experience_min_years=jmin, experience_max_years=jmax))
    assert r.experience_score == expected


def test_overqualification_penalty_is_bounded() -> None:
    r = score_match(cand(experience_level="lead"), NO_PREFS, job(experience_min_years=0, experience_max_years=1))
    assert r.experience_score == 40


# ---- preferences --------------------------------------------------------------------------
def test_role_similarity_synonyms() -> None:
    prefs = PreferenceSet(preferred_roles=("backend developer",))
    assert score_match(cand(), prefs, job(title="Backend Engineer")).role_score == 100
    assert score_match(cand(), prefs, job(title="Data Analyst")).role_score == 0


def test_role_falls_back_to_interests_then_neutral() -> None:
    assert score_match(cand(interests=("data analyst",)), NO_PREFS, job(title="Data Analyst")).role_score == 100
    r = score_match(cand(), NO_PREFS, job())
    assert r.role_score == 50 and r.uncertainties


def test_location_and_work_mode_scores() -> None:
    prefs = PreferenceSet(preferred_locations=("pune",), work_modes=("hybrid",))
    good = score_match(cand(), prefs, job(city="Pune", work_mode="hybrid"))
    assert good.location_score == 100 and good.work_mode_score == 100
    bad = score_match(cand(), prefs, job(city="Delhi", country="India", work_mode="onsite"))
    assert bad.location_score < 100 and bad.work_mode_score == 30
    remote = score_match(cand(), prefs, job(city=None, work_mode="remote"))
    assert remote.location_score == 100  # remote works from anywhere


def test_salary_score() -> None:
    prefs = PreferenceSet(salary_min=1_000_000)
    assert score_match(cand(), prefs, job(salary_min=1_200_000)).salary_score == 100
    assert score_match(cand(), prefs, job(salary_min=500_000)).salary_score == 50
    unknown = score_match(cand(), prefs, job())
    assert unknown.salary_score == 60 and unknown.uncertainties


def test_seniority_alignment() -> None:
    same = score_match(cand(experience_level="senior"), NO_PREFS, job(seniority="senior"))
    far = score_match(cand(experience_level="intern"), NO_PREFS, job(seniority="lead"))
    assert same.seniority_score == 100 and far.seniority_score <= 40


# ---- hard exclusions ----------------------------------------------------------------------
@pytest.mark.parametrize(
    ("prefs", "j", "needle"),
    [
        (PreferenceSet(excluded_companies=("acme",)), job(company="ACME"), "company"),
        (PreferenceSet(excluded_work_modes=("onsite",)), job(work_mode="onsite"), "work mode"),
        (PreferenceSet(excluded_locations=("pune",)), job(city="Pune"), "location"),
        (
            PreferenceSet(excluded_employment_types=("contract",)),
            job(employment_type="contract"),
            "employment type",
        ),
        (
            PreferenceSet(excluded_keywords=("gambling",)),
            job(description="Join our Gambling platform"),
            "keyword",
        ),
        (NO_PREFS, job(status="expired"), "no longer active"),
    ],
)
def test_hard_exclusions_zero_the_score_even_for_perfect_skill_match(prefs, j, needle) -> None:
    r = score_match(cand(), prefs, j)
    assert r.excluded is True
    assert r.overall_score == 0
    assert any(needle in reason.lower() for reason in r.exclusion_reasons)
    assert r.skills_score == 100  # breakdown still computed for transparency


def test_exclusion_wins_over_contradicting_positive_preference() -> None:
    prefs = PreferenceSet(work_modes=("onsite",), excluded_work_modes=("onsite",))
    assert score_match(cand(), prefs, job(work_mode="onsite")).excluded


def test_non_excluded_job_not_flagged() -> None:
    r = score_match(cand(), PreferenceSet(excluded_companies=("other",)), job())
    assert not r.excluded and r.exclusion_reasons == []


# ---- determinism / monotonicity -----------------------------------------------------------
def test_scoring_is_deterministic() -> None:
    j = job(required_skills=("python", "sql", "go"))
    assert score_match(cand(), NO_PREFS, j) == score_match(cand(), NO_PREFS, j)


def test_adding_matched_skill_never_lowers_overall() -> None:
    j = job(required_skills=("python", "sql", "go", "docker"), preferred_skills=("kafka",))
    universe = ["python", "sql", "go", "docker", "kafka"]
    for r in range(len(universe)):
        for subset in itertools.combinations(universe, r):
            before = score_match(cand(skills=frozenset(subset)), NO_PREFS, j).overall_score
            for extra in set(universe) - set(subset):
                after = score_match(cand(skills=frozenset((*subset, extra))), NO_PREFS, j).overall_score
                assert after >= before


def test_scores_bounded_0_100() -> None:
    r = score_match(cand(), NO_PREFS, job())
    for v in (r.overall_score, r.skills_score, r.experience_score, r.preference_score):
        assert 0 <= v <= 100


# ---- evidence-grounded explanation ---------------------------------------------------------
def test_explanation_lines_all_cite_evidence_and_label_kinds() -> None:
    c = cand(skills=frozenset({"python"}), evidence_text="used docker in a hackathon")
    r = score_match(c, NO_PREFS, job(required_skills=("python", "docker", "kubernetes")))
    lines = explain(r)
    assert lines and all(line.evidence for line in lines)
    by_kind = {line.kind for line in lines}
    assert {"confirmed", "unverified", "missing"} <= by_kind
    text = " ".join(line.text for line in lines).lower()
    assert "kubernetes" in text and "docker" in text
    assert "terraform" not in text  # nothing invented beyond the evidence


def test_explanation_for_excluded_job_states_reason() -> None:
    r = score_match(cand(), PreferenceSet(excluded_companies=("acme",)), job())
    lines = explain(r)
    assert lines[0].kind == "excluded"
