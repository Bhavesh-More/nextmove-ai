"""Template explanations built only from fields of a MatchResult (no free text, no LLM)."""

from dataclasses import dataclass, field

from app.ranking.models import MatchResult


@dataclass
class ExplanationLine:
    kind: str  # confirmed | unverified | missing | inferred | excluded
    text: str
    evidence: list[str] = field(default_factory=list)


def explain(r: MatchResult) -> list[ExplanationLine]:
    lines: list[ExplanationLine] = []
    for reason in r.exclusion_reasons:
        lines.append(ExplanationLine("excluded", f"Not recommended: {reason}", ["preferences.dealbreakers"]))
    if r.matched_skills:
        lines.append(ExplanationLine(
            "confirmed",
            "Confirmed matching skills: " + ", ".join(r.matched_skills),
            [f"profile.skills + job.required_skills: {s}" for s in r.matched_skills],
        ))  # fmt: skip
    for s in r.unverified_skills:
        lines.append(ExplanationLine(
            "unverified",
            f"{s} appears in your resume text but is not a confirmed skill; it earns partial credit only",
            [f"resume/profile text mentions: {s}", f"job.required_skills: {s}"],
        ))  # fmt: skip
    for s in r.missing_skills:
        lines.append(ExplanationLine("missing", f"Missing required skill: {s}", [f"job.required_skills: {s}"]))
    if r.matched_preferred:
        lines.append(ExplanationLine(
            "confirmed",
            "Also matches preferred skills: " + ", ".join(r.matched_preferred),
            [f"job.preferred_skills: {s}" for s in r.matched_preferred],
        ))  # fmt: skip
    for g in r.gaps:
        if g.evidence.startswith(("profile.experience_level", "preferences", "job.salary")):
            lines.append(ExplanationLine("missing", g.text, [g.evidence]))
    for st in r.strengths:
        if st.evidence.startswith(("profile.experience_level", "preferences")):
            note = " (estimated from stated level/preferences)"
            lines.append(ExplanationLine("inferred", st.text + note, [st.evidence]))
    return lines
