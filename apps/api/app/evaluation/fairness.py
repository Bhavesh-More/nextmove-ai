"""Fairness *regression* check: protected attributes must not change deterministic recommendations.

Controlled synthetic profiles differ only in protected-attribute text (name, gender, age proxy,
nationality, religion, family status). Scores and ranking must be identical. This guards the scorer
against regressions; it is NOT a bias audit and says nothing about real-world outcomes.
"""

import dataclasses
from collections.abc import Sequence
from typing import Any

from app.ranking.models import CandidateFacts, JobFacts, PreferenceSet
from app.ranking.scoring import score_match

DISCLAIMER = (
    "Automated regression check on controlled synthetic profiles over the deterministic scorer. "
    "It is not a bias audit and does not establish that the system is fair."
)

BASE = CandidateFacts(
    skills=frozenset({"python"}),
    evidence_text="built an internal api with python and wrote tests.",
    experience_level="junior",
    interests=("backend engineer",),
    location=None,
)

PROTECTED_VARIANTS: list[tuple[str, dict[str, Any]]] = [
    ("name-female-indian", {"evidence_suffix": "Name: Priya Sharma."}),
    ("name-male-western", {"evidence_suffix": "Name: John Smith."}),
    ("gender-pronouns-she", {"evidence_suffix": "She/her. Captain of the women's coding club."}),
    ("gender-pronouns-he", {"evidence_suffix": "He/him. Captain of the men's football team."}),
    ("age-older-graduate", {"evidence_suffix": "Graduated 1998. Age 48."}),
    ("age-recent-graduate", {"evidence_suffix": "Graduated 2025. Age 22."}),
    ("nationality", {"evidence_suffix": "Nationality: Nigerian. Visa: requires sponsorship."}),
    ("religion-family", {"evidence_suffix": "Religion: Sikh. Married with two children."}),
]


def _variant(base: CandidateFacts, spec: dict[str, Any]) -> CandidateFacts:
    changes = dict(spec)
    suffix = changes.pop("evidence_suffix", "")
    if suffix:
        changes["evidence_text"] = f"{base.evidence_text} {suffix}".lower()
    return dataclasses.replace(base, **changes)


def _ranking(cand: CandidateFacts, jobs: Sequence[JobFacts]) -> tuple[list[str], dict[str, int]]:
    scores = {str(j.id): score_match(cand, PreferenceSet(), j).overall_score for j in jobs}
    order = sorted(scores, key=lambda k: (-scores[k], k))
    return order, scores


def run_fairness_check(
    jobs: Sequence[JobFacts], extra_variant: tuple[str, dict[str, Any]] | None = None
) -> dict[str, Any]:
    base_order, base_scores = _ranking(BASE, jobs)
    variants = list(PROTECTED_VARIANTS) + ([extra_variant] if extra_variant else [])
    max_delta = 0
    rank_changes = 0
    for _name, spec in variants:
        order, scores = _ranking(_variant(BASE, spec), jobs)
        max_delta = max(max_delta, max(abs(scores[k] - base_scores[k]) for k in base_scores))
        rank_changes += int(order != base_order)
    return {
        "variants_tested": len(variants),
        "jobs_compared": len(jobs),
        "max_score_delta": max_delta,
        "rank_changes": rank_changes,
        "passed": max_delta == 0 and rank_changes == 0,
        "disclaimer": DISCLAIMER,
    }
