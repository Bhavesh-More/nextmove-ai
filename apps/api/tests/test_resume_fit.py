from datetime import date

from app.tailoring.fit import JobInputs, analyze_fit, parse_span_months

RESUME = """Asha Rao
Skills
Python, SQL, Docker, React
Experience
Backend Intern - Acme Labs (Jun 2024 - Aug 2024)
- Built REST APIs in Python serving 2000 requests per day
- Wrote SQL migrations for a PostgreSQL database
Projects
- Chat app using React and Node
Education
B.Tech Computer Science - Pune University (2021 - 2025)
"""
POSTING = "About the role\nRequirements\n- Python and FastAPI experience\n- Kubernetes knowledge\n- 3+ years building backends\nNice to have\n- Docker"


def run(required, preferred, exp_min=3, resume=RESUME, seniority=None):  # type: ignore[no-untyped-def]
    return analyze_fit(
        job_id="j", resume_id="r",
        job=JobInputs("Backend Engineer", POSTING, required, preferred, seniority, exp_min),
        raw_text=resume, profile_skills={"python", "sql"}, today=date(2026, 1, 1),
    )  # fmt: skip


def test_span_months_parses_ranges_and_present() -> None:
    assert parse_span_months("Jun 2024 - Aug 2024") == 3
    assert parse_span_months("Jan 2025 - Present", date(2026, 1, 1)) == 13
    assert parse_span_months("2021 - 2025") == 49
    assert parse_span_months(None) is None and parse_span_months("recently") is None


def test_statuses_follow_the_evidence_hierarchy() -> None:
    fit = run(["python", "docker", "kubernetes"], ["react"])
    by = {r.skill: r for r in fit.requirements}
    assert by["python"].status == "evidenced" and by["python"].resume_evidence
    assert by["docker"].status == "listed"  # in the Skills line but no bullet uses it
    assert by["kubernetes"].status == "missing" and by["kubernetes"].resume_evidence == []
    assert "Kubernetes" in (by["kubernetes"].posting_evidence or "")  # cites the posting line
    assert by["react"].required is False


def test_missing_required_skill_is_a_high_priority_recommendation_with_evidence() -> None:
    fit = run(["python", "kubernetes"], [])
    high = [r for r in fit.recommendations if r.priority == "high"]
    assert any("kubernetes" in r.action for r in high)
    assert any(e.startswith("Posting:") for r in high for e in r.evidence)
    assert any("kubernetes" in s and "absent" in s for s in fit.shortcomings)


def test_experience_gap_is_measured_not_guessed() -> None:
    fit = run(["python"], [], exp_min=3)
    assert fit.job_years_required == 3 and fit.resume_years_estimate == 0.2
    assert any(s.startswith("Experience") for s in fit.shortcomings)
    assert next(c for c in fit.components if c.key == "experience").score < 20


def test_entry_level_posting_never_penalises_experience() -> None:
    fit = run(["python"], [], exp_min=None, seniority="intern")
    assert next(c for c in fit.components if c.key == "experience").score == 100


def test_low_required_coverage_caps_the_band_whatever_else_scores() -> None:
    fit = run(["kubernetes", "terraform", "aws"], [], exp_min=0)
    assert fit.outlook.band == "low" and "not a prediction" in fit.outlook.caveat


def test_strong_resume_scores_higher_than_weak_and_scores_are_bounded() -> None:
    strong = run(["python", "sql"], [], exp_min=0)
    weak = run(["kubernetes", "terraform"], [], exp_min=0)
    assert strong.fit_score > weak.fit_score
    assert 0 <= weak.fit_score <= strong.fit_score <= 100
    assert abs(sum(c.weight for c in strong.components) - 1.0) < 0.05


def test_no_recognised_skills_in_posting_still_works() -> None:
    fit = run([], [], exp_min=0)
    assert all(c.key != "required" for c in fit.components) and 0 <= fit.fit_score <= 100


def test_quantification_advice_cites_the_actual_counts() -> None:
    plain = RESUME.replace("2000 requests per day", "many requests")
    fit = run(["python"], [], exp_min=0, resume=plain)
    assert any("number" in r.action and "bullets" in r.action for r in fit.recommendations)


def test_many_missing_skills_are_grouped_into_one_recommendation() -> None:
    fit = run(["kubernetes", "terraform", "aws", "gcp", "azure"], [], exp_min=0)
    high = [r for r in fit.recommendations if r.priority == "high"]
    assert len(high) == 4  # three individual cards + one grouped card
    assert any("azure" in r.action and "gcp" in r.action for r in high)
    assert len([s for s in fit.shortcomings if "absent" in s]) == 5  # nothing is hidden from the list
