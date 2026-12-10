"""Deterministic candidate-job scoring. No LLM is involved: every number comes from here.

overall = 0.40 * skills + 0.25 * experience_group + 0.35 * preference_group
  skills            = 0.75 * required_coverage + 0.25 * preferred_coverage   (confirmed=1, unverified=0.5)
  experience_group  = 0.60 * experience_fit + 0.40 * seniority_fit
  preference_group  = 0.40 * role + 0.25 * location + 0.20 * work_mode + 0.15 * salary
Hard exclusions (dealbreakers, expired job) are evaluated first and force overall = 0.
"""

import re

from app.ingestion.skills_vocab import canonical_skill, find_skills
from app.ranking.models import CandidateFacts, Evidence, JobFacts, MatchResult, PreferenceSet

LEVEL_ORDER = ["intern", "entry", "junior", "mid", "senior", "lead"]
LEVEL_YEARS = {"intern": 0, "entry": 0, "junior": 1, "mid": 3, "senior": 6, "lead": 9}

W_SKILLS, W_EXPERIENCE, W_PREFERENCE = 0.40, 0.25, 0.35
UNVERIFIED_CREDIT = 0.5


def _round(x: float) -> int:
    return max(0, min(100, int(x + 0.5)))


def _mentions(text: str, skill: str) -> bool:
    if not text:
        return False
    if skill in find_skills(text):
        return True
    return re.search(rf"(?<![\w+#.]){re.escape(skill)}(?![\w+#])", text, re.IGNORECASE) is not None


_ROLE_SYNONYMS = {"developer": "engineer", "programmer": "engineer", "dev": "engineer", "sde": "engineer",
                  "swe": "engineer", "engineering": "engineer"}  # fmt: skip
_ROLE_STOP = {"and", "of", "the", "a", "an", "for", "senior", "junior", "sr", "jr", "intern", "lead",
              "staff", "principal", "graduate", "associate", "entry", "level", "-"}  # fmt: skip


def _role_tokens(text: str) -> set[str]:
    words = re.findall(r"[a-z0-9+#.]+", text.lower())
    return {_ROLE_SYNONYMS.get(w, w) for w in words if w not in _ROLE_STOP}


def _exclusions(c: CandidateFacts, p: PreferenceSet, j: JobFacts) -> list[str]:
    reasons: list[str] = []
    if j.status != "active":
        reasons.append("Job is no longer active")
    if j.company.strip().lower() in {x.strip().lower() for x in p.excluded_companies}:
        reasons.append(f"Excluded company: {j.company}")
    if j.work_mode in p.excluded_work_modes:
        reasons.append(f"Excluded work mode: {j.work_mode}")
    if j.city and j.city.lower() in {x.lower() for x in p.excluded_locations}:
        reasons.append(f"Excluded location: {j.city}")
    if j.employment_type in p.excluded_employment_types:
        reasons.append(f"Excluded employment type: {j.employment_type}")
    haystack = f"{j.title}\n{j.description}".lower()
    for kw in p.excluded_keywords:
        if kw.strip() and kw.strip().lower() in haystack:
            reasons.append(f"Excluded keyword present: {kw.strip()}")
    return reasons


def score_match(c: CandidateFacts, p: PreferenceSet, j: JobFacts) -> MatchResult:
    strengths: list[Evidence] = []
    gaps: list[Evidence] = []
    unc: list[Evidence] = []

    # ---- skills --------------------------------------------------------------------------
    have = {canonical_skill(s) for s in c.skills}
    required = [canonical_skill(s) for s in j.required_skills]
    preferred = [canonical_skill(s) for s in j.preferred_skills]

    def split(skills: list[str]) -> tuple[list[str], list[str], list[str]]:
        ok = [s for s in skills if s in have]
        unv = [s for s in skills if s not in have and _mentions(c.evidence_text, s)]
        miss = [s for s in skills if s not in have and s not in unv]
        return ok, unv, miss

    ok_req, unv_req, miss_req = split(required)
    ok_pref, unv_pref, miss_pref = split(preferred)

    def coverage(skills: list[str], ok: list[str], unv: list[str]) -> float:
        return (len(ok) + UNVERIFIED_CREDIT * len(unv)) / len(skills)

    if required:
        req_cov = coverage(required, ok_req, unv_req)
        skills_raw = req_cov * 100
        if preferred:
            skills_raw = 0.75 * req_cov * 100 + 0.25 * coverage(preferred, ok_pref, unv_pref) * 100
    else:
        skills_raw = 50.0
        unc.append(Evidence("Job lists no required skills, so skill fit is neutral", "job.required_skills: (empty)"))
    skills_score = _round(skills_raw)

    for s in ok_req:
        strengths.append(Evidence(f"Has required skill: {s}", f"profile.skills + job.required_skills: {s}"))
    for s in miss_req:
        gaps.append(Evidence(f"Required skill not found on profile: {s}", f"job.required_skills: {s}"))
    for s in [*unv_req, *unv_pref]:
        unc.append(Evidence(
            f"{s} is mentioned in your resume text but not listed as a skill; confirm it to count fully",
            f"resume/profile text mentions: {s}",
        ))  # fmt: skip
    for s in miss_pref:
        gaps.append(Evidence(f"Preferred skill not found on profile: {s}", f"job.preferred_skills: {s}"))
    for s in ok_pref:
        strengths.append(Evidence(f"Has preferred skill: {s}", f"profile.skills + job.preferred_skills: {s}"))

    # ---- experience & seniority -------------------------------------------------------------
    level = c.experience_level
    if level is None:
        exp_score = 60
        unc.append(Evidence("Candidate experience level is not set; experience fit is a neutral estimate",
                            "profile.experience_level: (empty)"))  # fmt: skip
    elif j.experience_min_years is None and j.experience_max_years is None:
        exp_score = 70
        unc.append(Evidence("Job does not state required experience", "job.experience: (empty)"))
    else:
        years = LEVEL_YEARS.get(level, 0)
        lo = j.experience_min_years or 0
        hi = j.experience_max_years
        if years < lo:
            exp_score = _round(100 - 25 * (lo - years))
            gaps.append(Evidence(
                f"Experience level '{level}' (~{years}y) is below the {lo}y minimum",
                f"profile.experience_level: {level}; job.experience_min_years: {lo}",
            ))  # fmt: skip
        elif hi is not None and years > hi:
            exp_score = _round(max(40, 100 - 10 * (years - hi)))
        else:
            exp_score = 100
            strengths.append(Evidence(f"Experience level '{level}' fits the stated range",
                                      f"profile.experience_level: {level}"))  # fmt: skip

    if level is None:
        sen_score = 60
    elif j.seniority is None or j.seniority not in LEVEL_ORDER:
        sen_score = 70
    else:
        diff = abs(LEVEL_ORDER.index(level) - LEVEL_ORDER.index(j.seniority))
        sen_score = {0: 100, 1: 70, 2: 40}.get(diff, 10)

    # ---- preferences -----------------------------------------------------------------------
    roles = p.preferred_roles or c.interests
    if roles:
        title_tokens = _role_tokens(j.title)
        best = 0.0
        for role in roles:
            rt = _role_tokens(role)
            if rt:
                best = max(best, len(rt & title_tokens) / len(rt))
        role_score = _round(best * 100)
        if role_score >= 80:
            strengths.append(Evidence(f"Job title matches a target role ({j.title})",
                                      "preferences.preferred_roles/profile.career_interests"))  # fmt: skip
    else:
        role_score = 50
        unc.append(Evidence("No target roles or interests set, so role fit is neutral",
                            "preferences.preferred_roles: (empty)"))  # fmt: skip

    wanted_locs = [x.lower() for x in (p.preferred_locations or ((c.location,) if c.location else ()))]
    wanted_locs = [w.split(",")[0].strip() for w in wanted_locs] + [
        w.split(",")[-1].strip() for w in wanted_locs if "," in w
    ]
    if j.work_mode == "remote":
        loc_score = 100
    elif not wanted_locs:
        loc_score = 70
    elif (j.city and j.city.lower() in wanted_locs) or (j.country and j.country.lower() in wanted_locs):
        loc_score = 100
        strengths.append(Evidence(f"Location matches preference ({j.city or j.country})",
                                  "preferences.preferred_locations"))  # fmt: skip
    elif not j.city and not j.country:
        loc_score = 50
    else:
        loc_score = 20
        gaps.append(Evidence(f"Job location {j.city or j.country} is not in preferred locations",
                             "preferences.preferred_locations"))  # fmt: skip

    if not p.work_modes:
        mode_score = 70
    elif j.work_mode == "unknown":
        mode_score = 60
    elif j.work_mode in p.work_modes:
        mode_score = 100
        strengths.append(Evidence(f"Work mode '{j.work_mode}' matches preference", "preferences.work_modes"))
    else:
        mode_score = 30

    if p.salary_min is None:
        sal_score = 70
    else:
        top = j.salary_max or j.salary_min
        if top is None:
            sal_score = 60
            unc.append(Evidence("Salary is not listed, so it cannot be compared to your minimum",
                                "job.salary: (empty)"))  # fmt: skip
        else:
            sal_score = _round(min(1.0, top / p.salary_min) * 100)
            if sal_score < 100:
                gaps.append(Evidence(f"Listed salary {top} is below your minimum {p.salary_min}",
                                     "job.salary; preferences.salary_min"))  # fmt: skip

    experience_group = 0.6 * exp_score + 0.4 * sen_score
    pref_group = 0.40 * role_score + 0.25 * loc_score + 0.20 * mode_score + 0.15 * sal_score
    overall = W_SKILLS * skills_score + W_EXPERIENCE * experience_group + W_PREFERENCE * pref_group

    reasons = _exclusions(c, p, j)
    return MatchResult(
        overall_score=0 if reasons else _round(overall),
        skills_score=skills_score,
        experience_score=exp_score,
        preference_score=_round(pref_group),
        seniority_score=sen_score,
        role_score=role_score,
        location_score=loc_score,
        work_mode_score=mode_score,
        salary_score=sal_score,
        matched_skills=sorted(ok_req),
        missing_skills=sorted(miss_req),
        unverified_skills=sorted(unv_req),
        matched_preferred=sorted(ok_pref),
        missing_preferred=sorted(miss_pref),
        strengths=strengths,
        gaps=gaps,
        uncertainties=unc,
        excluded=bool(reasons),
        exclusion_reasons=reasons,
    )
