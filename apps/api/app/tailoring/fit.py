# ruff: noqa: E501  (user-facing advice strings are kept on one line each)
"""Deterministic resume-vs-job fit analysis. Every claim cites a resume line or a posting line.

The score is a transparent rubric, not a prediction: nobody can know a real shortlisting probability because it
depends on the applicant pool and the recruiter. The `outlook` band says how this resume reads against the
posting's stated requirements, which is what screens (human or automated) actually check first.
"""

import re
from dataclasses import dataclass
from datetime import date
from typing import Literal

from pydantic import BaseModel

from app.ingestion.skills_vocab import canonical_skill, find_skills
from app.services.resume_extraction import ParsedResume, extract_structured

Status = Literal["evidenced", "listed", "mentioned", "missing"]
Band = Literal["strong", "good", "fair", "low"]

CREDIT: dict[str, float] = {"evidenced": 1.0, "listed": 0.8, "mentioned": 0.6, "missing": 0.0}
WEIGHTS = {"required": 0.45, "preferred": 0.10, "experience": 0.20, "keywords": 0.15, "quality": 0.10}
SENIORITY_YEARS = {"intern": 0, "entry": 0, "junior": 1, "senior": 5, "lead": 7}
_STOP = {"and", "the", "for", "with", "our", "you", "your", "senior", "junior", "lead", "staff", "remote", "m/f/d"}
_NUMBER = re.compile(r"\d")
_MONTHS = {
    m: i for i, m in enumerate(["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"], 1)
}
_DATE_TOKEN = re.compile(
    r"(?:(?P<mon>[A-Za-z]{3})[a-z]*\.?\s+)?(?P<year>(?:19|20)\d{2})|(?P<now>present|current|now)", re.I
)


class RequirementFit(BaseModel):
    skill: str
    required: bool
    status: Status
    resume_evidence: list[str]
    posting_evidence: str | None


class FitComponent(BaseModel):
    key: str
    label: str
    score: int  # 0-100
    weight: float
    detail: str


class Recommendation(BaseModel):
    priority: Literal["high", "medium", "low"]
    action: str
    why: str
    evidence: list[str]


class Outlook(BaseModel):
    band: Band
    label: str
    summary: str
    caveat: str


class ResumeFit(BaseModel):
    job_id: str
    resume_id: str
    fit_score: int
    outlook: Outlook
    components: list[FitComponent]
    requirements: list[RequirementFit]
    strengths: list[str]
    shortcomings: list[str]
    recommendations: list[Recommendation]
    resume_years_estimate: float | None
    job_years_required: int | None


CAVEAT = (
    "This is a transparent rubric over your resume text and the posting, not a prediction. The real chance also "
    "depends on how many people apply and on the recruiter."
)


@dataclass
class JobInputs:
    job_title: str
    description: str
    required: list[str]
    preferred: list[str]
    seniority: str | None
    exp_min: int | None


def _months_between(a: tuple[int, int], b: tuple[int, int]) -> int:
    return max(0, (b[0] - a[0]) * 12 + (b[1] - a[1]) + 1)


def parse_span_months(dates: str | None, today: date | None = None) -> int | None:
    """'Jun 2024 - Aug 2024' -> 3. 'Jan 2023 - Present' uses today. Returns None when the text has no usable dates."""
    if not dates:
        return None
    today = today or date.today()
    tokens = []
    for m in _DATE_TOKEN.finditer(dates):
        if m["now"]:
            tokens.append((today.year, today.month))
        else:
            tokens.append((int(m["year"]), _MONTHS.get((m["mon"] or "").lower()[:3], 1 if not m["mon"] else 1)))
    if not tokens:
        return None
    if len(tokens) == 1:
        return 12 if "present" not in dates.lower() else _months_between(tokens[0], (today.year, today.month))
    return _months_between(tokens[0], tokens[-1])


def estimate_years(parsed: ParsedResume, today: date | None = None) -> float | None:
    spans = [parse_span_months(e.dates, today) for e in parsed.experience]
    known = [s for s in spans if s is not None]
    return round(sum(known) / 12, 1) if known else None


def _lines(text: str) -> list[str]:
    return [ln.strip(" \t-•*▪–") for ln in text.splitlines() if ln.strip()]


def _snippet(line: str, limit: int = 180) -> str:
    return line if len(line) <= limit else line[: limit - 1].rstrip() + "…"


def _evidence_lines(lines: list[str], skill: str, limit: int = 2) -> list[str]:
    out: list[str] = []
    for ln in lines:
        if skill in find_skills(ln):
            out.append(_snippet(ln))
            if len(out) == limit:
                break
    return out


def _bullets(parsed: ParsedResume) -> list[str]:
    out = [ln for e in parsed.experience for ln in e.description.splitlines() if ln.strip()]
    out.extend(p for p in parsed.projects if p.strip())
    return out


def _band(score: int, req_cov: float | None) -> Band:
    if req_cov is not None and req_cov < 0.4:
        return "low"
    return "strong" if score >= 80 else "good" if score >= 65 else "fair" if score >= 45 else "low"


_OUTLOOK = {
    "strong": (
        "Strong fit",
        "Your resume covers the posting's stated requirements; it should read well in a first screen.",
    ),
    "good": ("Good fit", "Most requirements are covered. Closing the gaps below would make it clearly competitive."),
    "fair": ("Partial fit", "Some core requirements are missing or only weakly evidenced; expect a tougher screen."),
    "low": (
        "Weak fit as written",
        "Key requirements are missing from your resume, so a screen would likely pass over it.",
    ),
}


def analyze_fit(
    *,
    job_id: str,
    resume_id: str,
    job: JobInputs,
    raw_text: str,
    profile_skills: set[str],
    today: date | None = None,
) -> ResumeFit:
    parsed = extract_structured(raw_text)
    lines = _lines(raw_text)
    post_lines = _lines(job.description)
    listed = {canonical_skill(s) for s in [*profile_skills, *parsed.skills]}
    in_text = find_skills(raw_text)
    bullet_skills = set().union(*(find_skills(b) for b in _bullets(parsed))) if _bullets(parsed) else set()

    def status(skill: str) -> Status:
        if skill in bullet_skills:
            return "evidenced"
        if skill in listed:
            return "listed"
        return "mentioned" if skill in in_text else "missing"

    reqs: list[RequirementFit] = []
    for required, names in ((True, job.required), (False, job.preferred)):
        for raw in names:
            sk = canonical_skill(raw)
            st = status(sk)
            posting = next((_snippet(ln, 220) for ln in post_lines if sk in find_skills(ln)), None)
            reqs.append(RequirementFit(skill=sk, required=required, status=st,
                                       resume_evidence=_evidence_lines(lines, sk) if st != "missing" else [],
                                       posting_evidence=posting))  # fmt: skip

    req_items = [r for r in reqs if r.required]
    pref_items = [r for r in reqs if not r.required]
    req_cov = sum(CREDIT[r.status] for r in req_items) / len(req_items) if req_items else None
    pref_cov = sum(CREDIT[r.status] for r in pref_items) / len(pref_items) if pref_items else None

    years = estimate_years(parsed, today)
    need = job.exp_min if job.exp_min is not None else SENIORITY_YEARS.get(job.seniority or "")
    if need is None or need == 0:
        exp_score, exp_detail = (
            1.0,
            "The posting does not require prior experience." if need == 0 else "No experience requirement stated.",
        )
    elif years is None:
        exp_score, exp_detail = 0.5, f"Posting wants {need}+ years; your resume has no dates to measure experience."
    else:
        exp_score = min(1.0, years / need)
        exp_detail = f"Posting wants {need}+ years; your resume shows about {years} years of dated experience."

    title_terms = [t for t in re.findall(r"[^\W\d_][^\W\d_+#.]{2,}[+#]*", job.job_title.lower()) if t not in _STOP]
    low_text = raw_text.lower()
    hit_terms = [t for t in title_terms if t in low_text]
    kw_cov = len(hit_terms) / len(title_terms) if title_terms else 1.0

    bullets = _bullets(parsed)
    quantified = [b for b in bullets if _NUMBER.search(b)]
    checks = {
        "skills section": bool(parsed.skills),
        "experience or projects": bool(parsed.experience or parsed.projects),
        "education": bool(parsed.education),
        "measurable results (numbers in bullets)": bool(bullets) and len(quantified) / len(bullets) >= 0.3,
        "enough detail (bullets)": len(bullets) >= 4,
    }
    quality = sum(checks.values()) / len(checks)

    parts: dict[str, float | None] = {
        "required": req_cov, "preferred": pref_cov, "experience": exp_score, "keywords": kw_cov, "quality": quality,
    }  # fmt: skip
    active = {k: v for k, v in parts.items() if v is not None}
    total_w = sum(WEIGHTS[k] for k in active)
    score = round(100 * sum(WEIGHTS[k] * v for k, v in active.items()) / total_w)

    def comp(key: str, label: str, v: float | None, detail: str) -> FitComponent | None:
        return None if v is None else FitComponent(key=key, label=label, score=round(100 * v),
                                                   weight=round(WEIGHTS[key] / total_w, 2), detail=detail)  # fmt: skip

    n_ev = sum(r.status == "evidenced" for r in req_items)
    components = [c for c in [
        comp("required", "Required skills", req_cov, f"{n_ev} of {len(req_items)} backed by a bullet; weaker proof counts partly."),
        comp("preferred", "Nice-to-have skills", pref_cov, f"{sum(r.status != 'missing' for r in pref_items)} of {len(pref_items)} present."),
        comp("experience", "Experience level", exp_score, exp_detail),
        comp("keywords", "Role keywords", kw_cov, f"{len(hit_terms)} of {len(title_terms)} words from the job title appear in your resume."),
        comp("quality", "Resume completeness", quality, f"{sum(checks.values())} of {len(checks)} checks pass."),
    ] if c]  # fmt: skip

    strengths: list[str] = []
    shortcomings: list[str] = []
    recs: list[Recommendation] = []

    missing_req = [r for r in req_items if r.status == "missing"]
    grouped = {r.skill for r in missing_req[3:]}  # the first three get their own card; the rest share one
    for r in req_items:
        if r.skill in grouped:
            shortcomings.append(f"{r.skill}: required by the posting but absent from your resume.")
            continue
        if r.status == "evidenced":
            strengths.append(f"{r.skill}: required, and shown in your resume.")
        elif r.status == "missing":
            shortcomings.append(f"{r.skill}: required by the posting but absent from your resume.")
            recs.append(Recommendation(priority="high",
                action=f"If you have used {r.skill}, add it to Skills and to a bullet that shows what you built with it. If not, treat it as a skill to learn before applying.",
                why="Screens check required skills first, and nothing in your resume mentions it.",
                evidence=[f"Posting: {r.posting_evidence}"] if r.posting_evidence else []))  # fmt: skip
        elif r.status in ("listed", "mentioned"):
            where = (
                "listed under skills but no bullet shows it in use"
                if r.status == "listed"
                else "mentioned in text but not listed as a skill"
            )
            shortcomings.append(f"{r.skill}: {where}.")
            recs.append(Recommendation(priority="medium",
                action=("Add a bullet that shows " if r.status == "listed" else "List it under Skills and add a bullet that shows ") + f"{r.skill} in use.",
                why="Skills without proof read as weaker than skills tied to a project or role.",
                evidence=[f"Resume: {e}" for e in r.resume_evidence] + ([f"Posting: {r.posting_evidence}"] if r.posting_evidence else [])))  # fmt: skip
    if grouped:
        grouped_names = ", ".join(sorted(grouped))
        recs.append(
            Recommendation(
                priority="high",
                action=f"Also required and absent from your resume: {grouped_names}. Add the ones you have used; plan to learn the rest.",
                why="A long list of missing requirements is the strongest signal that the role is a stretch right now.",
                evidence=[f"Posting: {r.posting_evidence}" for r in missing_req[3:6] if r.posting_evidence],
            )
        )
    missing_pref = [r.skill for r in pref_items if r.status == "missing"]
    if missing_pref:
        recs.append(Recommendation(priority="low", action=f"Nice to have, not required: {', '.join(missing_pref[:6])}.",
                                   why="Preferred skills break ties between otherwise similar candidates.", evidence=[]))  # fmt: skip
    for r in pref_items:
        if r.status == "evidenced":
            strengths.append(f"{r.skill}: a nice-to-have you already show.")

    if need and years is not None and years < need:
        shortcomings.append(f"Experience: the posting wants {need}+ years; your resume shows about {years}.")
        recs.append(Recommendation(priority="high" if years < need / 2 else "medium",
            action="Make relevant projects and internships prominent, with dates, scope and outcomes, to offset the gap in years.",
            why="Experience is the second thing screens check.", evidence=[exp_detail]))  # fmt: skip
    elif need and years is None:
        recs.append(Recommendation(priority="medium", action="Add dates to every role so experience can be measured.",
                                   why="Without dates, a screen cannot tell how much experience you have.", evidence=[exp_detail]))  # fmt: skip
    elif need and years is not None:
        strengths.append(f"Experience: about {years} years against {need}+ required.")

    for label, ok in checks.items():
        if not ok:
            shortcomings.append(f"Resume gap: no {label}.")
            tip = {
                "measurable results (numbers in bullets)": f"Quantify results: only {len(quantified)} of {len(bullets)} bullets contain a number (users, speed-ups, sizes, percentages)."
            }.get(label, f"Add or expand: {label}.")
            recs.append(Recommendation(priority="medium" if "numbers" in label else "low", action=tip,
                                       why="Complete, measurable resumes are easier to screen in.", evidence=[]))  # fmt: skip
    if title_terms and len(hit_terms) < len(title_terms):
        absent = [t for t in title_terms if t not in low_text]
        recs.append(Recommendation(priority="low", action=f"Echo the role's wording where it is true for you: {', '.join(absent)}.",
                                   why="Automated screens match on the job title's words.", evidence=[f"Job title: {job.job_title}"]))  # fmt: skip
    if hit_terms and len(hit_terms) == len(title_terms):
        strengths.append("Your resume uses the role's own wording.")

    label, summary = _OUTLOOK[_band(score, req_cov)]
    band = _band(score, req_cov)
    order = {"high": 0, "medium": 1, "low": 2}
    recs.sort(key=lambda r: order[r.priority])
    return ResumeFit(
        job_id=job_id, resume_id=resume_id, fit_score=score,
        outlook=Outlook(band=band, label=label, summary=summary, caveat=CAVEAT),
        components=components, requirements=reqs, strengths=strengths, shortcomings=shortcomings,
        recommendations=recs, resume_years_estimate=years, job_years_required=need,
    )  # fmt: skip
