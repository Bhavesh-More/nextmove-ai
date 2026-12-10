"""Measures the template explainer: evidence coverage, unsupported claims, schema validity.

This evaluates our deterministic explanations. It says nothing about LLM-written prose.
"""

from collections.abc import Sequence

from pydantic import ValidationError

from app.ingestion.skills_vocab import canonical_skill, find_skills
from app.ranking.explain import ExplanationLine, explain
from app.ranking.models import CandidateFacts, JobFacts, PreferenceSet
from app.ranking.scoring import score_match
from app.schemas.matching import MatchOut
from app.services.recommendations import to_match_out


def evidence_coverage(lines: Sequence[ExplanationLine]) -> float:
    if not lines:
        return 1.0
    return sum(1 for ln in lines if ln.evidence) / len(lines)


def unsupported_claims(lines: Sequence[ExplanationLine], cand: CandidateFacts, job: JobFacts) -> list[str]:
    """Skills named in an explanation that appear in neither the job nor the candidate's data."""
    known = (
        {canonical_skill(s) for s in cand.skills}
        | {canonical_skill(s) for s in [*job.required_skills, *job.preferred_skills]}
        | find_skills(cand.evidence_text)
    )
    bad: set[str] = set()
    for ln in lines:
        bad |= find_skills(ln.text) - known
    return sorted(bad)


def evaluate_explanations(triples: Sequence[tuple[CandidateFacts, PreferenceSet, JobFacts]]) -> dict[str, float | int]:
    total_lines = covered = lines_with_unsupported = valid = 0
    for cand, prefs, job in triples:
        result = score_match(cand, prefs, job)
        lines = explain(result)
        total_lines += len(lines)
        covered += sum(1 for ln in lines if ln.evidence)
        for ln in lines:
            if unsupported_claims([ln], cand, job):
                lines_with_unsupported += 1
        try:
            MatchOut.model_validate(to_match_out(job.id, result).model_dump())
            valid += 1
        except ValidationError:
            pass
    n = len(triples)
    return {
        "evidence_coverage": covered / total_lines if total_lines else 1.0,
        "unsupported_claim_rate": lines_with_unsupported / total_lines if total_lines else 0.0,
        "structured_output_validity": valid / n if n else 1.0,
        "lines_checked": total_lines,
        "matches_checked": n,
    }
