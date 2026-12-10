import pytest

from app.ingestion.normalize import (
    canonicalize_url,
    clean_description,
    dedupe_key,
    detect_seniority,
    extract_skills,
    normalize_employment_type,
    normalize_location,
    normalize_title,
    parse_experience,
    url_hash,
)


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("  Sr. Backend   Engineer (m/f/d) ", "Senior Backend Engineer"),
        ("jr. data analyst", "Junior Data Analyst"),
        ("Software Engineer - Intern (Remote)", "Software Engineer - Intern (Remote)"),
        ("ML ENGINEER", "ML Engineer"),
    ],
)
def test_normalize_title(raw: str, expected: str) -> None:
    assert normalize_title(raw) == expected


@pytest.mark.parametrize(
    ("title", "level"),
    [
        ("Software Engineering Intern", "intern"),
        ("Junior Developer", "junior"),
        ("Graduate Software Engineer", "entry"),
        ("Senior Backend Engineer", "senior"),
        ("Staff Engineer", "lead"),
        ("Engineering Lead", "lead"),
        ("Backend Engineer", None),
    ],
)
def test_detect_seniority(title: str, level: str | None) -> None:
    assert detect_seniority(title) == level


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("Full-time", "full_time"),
        ("full time", "full_time"),
        ("FT", "full_time"),
        ("Part Time", "part_time"),
        ("Contractor", "contract"),
        ("Internship", "internship"),
        ("Temp", "temporary"),
        ("", "unknown"),
        (None, "unknown"),
        ("gibberish", "unknown"),
    ],
)
def test_normalize_employment_type(raw: str | None, expected: str) -> None:
    assert normalize_employment_type(raw) == expected


@pytest.mark.parametrize(
    ("raw", "city", "country", "mode"),
    [
        ("Pune, India", "Pune", "India", "onsite"),
        ("Bangalore", "Bengaluru", None, "onsite"),
        ("Remote", None, None, "remote"),
        ("Remote - India", None, "India", "remote"),
        ("Hybrid - Mumbai", "Mumbai", None, "hybrid"),
        ("Mumbai (Hybrid)", "Mumbai", None, "hybrid"),
        ("", None, None, "unknown"),
    ],
)
def test_normalize_location(raw, city, country, mode) -> None:
    loc = normalize_location(raw)
    assert (loc.city, loc.country, loc.work_mode) == (city, country, mode)


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("2-4 years", (2, 4)),
        ("3+ years", (3, None)),
        ("5 yrs", (5, 5)),
        ("Fresher", (0, 0)),
        ("0-1 years", (0, 1)),
        ("lots", None),
        (None, None),
    ],
)
def test_parse_experience(raw, expected) -> None:
    assert parse_experience(raw) == expected


def test_clean_description_strips_html_and_whitespace() -> None:
    html = "<p>Build <b>APIs</b></p>\n\n<ul><li>Python</li></ul>  &amp; more"
    out = clean_description(html)
    assert "<" not in out and "&amp;" not in out
    assert "Build APIs" in out and "Python" in out and "& more" in out
    assert "  " not in out


def test_extract_skills_required_vs_preferred() -> None:
    desc = (
        "About us\nWe build things.\n\nRequirements\n- 2 years of Python and PostgreSQL\n- Docker, k8s\n\n"
        "Nice to have\n- Experience with Kafka\n- Rust"
    )
    skills = extract_skills(desc)
    assert {"python", "postgresql", "docker", "kubernetes"} <= set(skills.required)
    assert {"kafka", "rust"} <= set(skills.preferred)
    assert not set(skills.required) & set(skills.preferred)


def test_extract_skills_without_sections_defaults_to_required() -> None:
    skills = extract_skills("We use React and TypeScript daily.")
    assert {"react", "typescript"} <= set(skills.required)


def test_skill_matching_uses_word_boundaries() -> None:
    assert "java" not in extract_skills("We love JavaScript").required
    assert "go" not in extract_skills("Ready to go the extra mile").required


def test_canonical_url_strips_tracking_and_fragments() -> None:
    a = canonicalize_url("HTTPS://Jobs.Example.com/roles/42/?utm_source=x&ref=abc&id=7#apply")
    b = canonicalize_url("https://jobs.example.com/roles/42?id=7&ref=abc")
    assert a == b
    assert url_hash(a) == url_hash(b)
    assert len(url_hash(a)) == 64


def test_dedupe_key_is_case_and_punctuation_insensitive() -> None:
    assert dedupe_key("Acme, Inc.", "Backend Engineer", "Pune") == dedupe_key("acme inc", "backend  engineer", "pune")
    assert dedupe_key("Acme", "Backend Engineer", "Pune") != dedupe_key("Acme", "Backend Engineer", "Delhi")


def test_clean_description_handles_double_encoded_html_and_drops_tracking_urls() -> None:
    from app.ingestion.normalize import clean_description

    raw = "&lt;p&gt;Build &lt;b&gt;APIs&lt;/b&gt; &amp;amp; more&lt;/p&gt;&lt;p&gt;Apply: https://track.example.com/x?id=1&lt;/p&gt;"
    out = clean_description(raw)
    assert "<" not in out and "track.example.com" not in out
    assert out.splitlines()[0].startswith("Build APIs")


def test_rest_matches_the_acronym_not_the_english_word() -> None:
    from app.ingestion.skills_vocab import find_skills

    assert "rest" not in find_skills("You will join the rest of the team and rest assured")
    assert "rest" in find_skills("Design REST endpoints") and "rest" in find_skills("build RESTful services")
