"""Evidence validation for tailored resume text.

A suggested bullet may only re-word facts that are already in the ORIGINAL bullet. It must not add
numbers, skills/technologies, or new proper nouns (employers, products). The check is deliberately
conservative: it can reject a harmless rewording, but it should never let an invented claim through.
"""

import re
from dataclasses import dataclass

from app.ingestion.skills_vocab import find_skills

MAX_GROWTH_FACTOR = 2
MAX_GROWTH_PAD = 80
_NUMBER = re.compile(r"\d+(?:[.,]\d+)*")
_WORD = re.compile(r"[A-Za-z][A-Za-z0-9+#.\-]*")


@dataclass(frozen=True)
class Violation:
    kind: str  # empty | length | number | skill | proper_noun
    detail: str


def _numbers(text: str) -> set[str]:
    out = set()
    for m in _NUMBER.findall(text):
        n = m.replace(",", "")
        if "." in n:
            n = n.rstrip("0").rstrip(".")
        out.add(n)
    return out


def _capitalised_words(text: str) -> set[str]:
    """Capitalised (not ALL-CAPS) words that are not the first word of the text or a sentence."""
    words = set()
    for sentence in re.split(r"(?<=[.!?])\s+", text):
        for i, w in enumerate(_WORD.findall(sentence)):
            if i > 0 and w[0].isupper() and not w.isupper():
                words.add(w.lower().strip(".-"))
    return words


def find_violations(original: str, suggestion: str) -> list[Violation]:
    violations: list[Violation] = []
    if not suggestion.strip():
        return [Violation("empty", "suggestion is empty")]
    if len(suggestion) > MAX_GROWTH_FACTOR * len(original) + MAX_GROWTH_PAD:
        violations.append(Violation("length", "suggestion is much longer than the original"))
    for n in sorted(_numbers(suggestion) - _numbers(original)):
        violations.append(Violation("number", f"number not present in the original: {n}"))
    for s in sorted(find_skills(suggestion) - find_skills(original)):
        violations.append(Violation("skill", f"skill/technology not present in the original bullet: {s}"))
    original_words = {w.lower().strip(".-") for w in _WORD.findall(original)}
    new_nouns = _capitalised_words(suggestion) - original_words
    # skills are reported by the skill check above; don't double-report them as proper nouns
    skill_words = {w.lower() for s in find_skills(suggestion) for w in s.split()}
    for noun in sorted(new_nouns - skill_words):
        violations.append(Violation("proper_noun", f"name not present in the original: {noun}"))
    return violations
