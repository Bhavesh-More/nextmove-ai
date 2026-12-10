"""PDF text extraction and rule-based structured extraction.

Resume text is untrusted data: it is only ever parsed into fields, never interpreted as
instructions. An LLM-backed extractor can implement the same `extract_structured` contract
(see Task 8); the rule-based version keeps parsing deterministic and free of API cost.
"""

import re
from dataclasses import dataclass, field
from io import BytesIO

from pypdf import PdfReader
from pypdf.errors import PyPdfError


class PdfParseError(Exception):
    pass


class EmptyDocumentError(Exception):
    pass


@dataclass
class ParsedExperience:
    title: str
    company: str
    dates: str | None = None
    description: str = ""


@dataclass
class ParsedEducation:
    degree: str
    institution: str
    dates: str | None = None


@dataclass
class ParsedResume:
    skills: list[str] = field(default_factory=list)
    experience: list[ParsedExperience] = field(default_factory=list)
    education: list[ParsedEducation] = field(default_factory=list)
    projects: list[str] = field(default_factory=list)
    certifications: list[str] = field(default_factory=list)


MAX_PAGES = 30


def extract_pdf_text(data: bytes) -> str:
    try:
        reader = PdfReader(BytesIO(data))
        if reader.is_encrypted:
            raise PdfParseError("Encrypted PDFs are not supported")
        pages = reader.pages[:MAX_PAGES]
        text = "\n".join((p.extract_text() or "") for p in pages)
    except PdfParseError:
        raise
    except (PyPdfError, ValueError, KeyError, OSError, RecursionError) as exc:
        raise PdfParseError(f"Could not parse PDF: {type(exc).__name__}") from exc
    except Exception as exc:  # pypdf can raise assorted errors on corrupt input
        raise PdfParseError(f"Could not parse PDF: {type(exc).__name__}") from exc
    if not text.strip():
        raise EmptyDocumentError("PDF contains no extractable text")
    return text


_SECTION_ALIASES = {
    "skills": {"skills", "technical skills", "key skills"},
    "experience": {"experience", "work experience", "professional experience", "internships"},
    "education": {"education", "academics"},
    "projects": {"projects", "personal projects"},
    "certifications": {"certifications", "certificates"},
}
_HEADING_LOOKUP = {a: k for k, v in _SECTION_ALIASES.items() for a in v}
_BULLET = re.compile(r"^\s*[-•*▪–]\s+")
_ENTRY = re.compile(r"^(?P<first>.+?)\s+[-–—]\s+(?P<second>.+?)(?:\s*\((?P<dates>[^)]*)\))?\s*$")


def _split_sections(text: str) -> dict[str, list[str]]:
    sections: dict[str, list[str]] = {}
    current: str | None = None
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        key = _HEADING_LOOKUP.get(line.rstrip(":").lower())
        if key:
            current = key
            sections.setdefault(key, [])
        elif current:
            sections[current].append(line)
    return sections


def _split_skills(lines: list[str]) -> list[str]:
    seen: dict[str, str] = {}
    for line in lines:
        for part in re.split(r"[,;|•]", _BULLET.sub("", line)):
            name = part.strip()
            if 0 < len(name) <= 60:
                seen.setdefault(name.lower(), name)
    return list(seen.values())


def extract_structured(text: str) -> ParsedResume:
    sections = _split_sections(text)
    parsed = ParsedResume(skills=_split_skills(sections.get("skills", [])))

    current: ParsedExperience | None = None
    for line in sections.get("experience", []):
        if _BULLET.match(line):
            if current is not None:
                bullet = _BULLET.sub("", line)
                current.description = f"{current.description}\n{bullet}".strip()
            continue
        m = _ENTRY.match(line)
        if m:
            current = ParsedExperience(
                title=m["first"].strip(), company=m["second"].strip(), dates=m["dates"]
            )
            parsed.experience.append(current)

    for line in sections.get("education", []):
        m = _ENTRY.match(line)
        if m:
            parsed.education.append(
                ParsedEducation(degree=m["first"].strip(), institution=m["second"].strip(), dates=m["dates"])
            )
        elif line:
            parsed.education.append(ParsedEducation(degree="", institution=line))

    parsed.projects = [_BULLET.sub("", ln) for ln in sections.get("projects", [])]
    parsed.certifications = [_BULLET.sub("", ln) for ln in sections.get("certifications", [])]
    return parsed
