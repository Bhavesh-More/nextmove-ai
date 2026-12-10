import hashlib
import html
import re
from dataclasses import dataclass
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from app.ingestion.skills_vocab import find_skills

_ACRONYMS = {"ml", "ai", "qa", "ui", "ux", "sde", "sre", "it", "hr", "api", "ios", "sql", "nlp", "llm"}
_GENDER_TAG = re.compile(r"\((?:m|f|w|d|x|/|\s|all genders)+\)", re.IGNORECASE)


def normalize_title(raw: str) -> str:
    text = re.sub(r"\s+", " ", raw).strip()
    text = _GENDER_TAG.sub("", text)
    letters = re.sub(r"[^A-Za-z]", "", text)
    needs_case = bool(letters) and (letters.islower() or letters.isupper())
    text = re.sub(r"\bsr\b\.?", "Senior", text, flags=re.IGNORECASE)
    text = re.sub(r"\bjr\b\.?", "Junior", text, flags=re.IGNORECASE)
    text = re.sub(r"\s+", " ", text).strip()
    if needs_case:
        text = " ".join(w.upper() if w.lower() in _ACRONYMS else w.capitalize() for w in text.split(" "))
    return text


def detect_seniority(title: str) -> str | None:
    t = title.lower()
    if re.search(r"\bintern(ship)?\b", t):
        return "intern"
    if re.search(r"\b(lead|principal|staff|head)\b", t):
        return "lead"
    if re.search(r"\b(senior|sr)\b", t):
        return "senior"
    if re.search(r"\b(junior|jr)\b", t):
        return "junior"
    if re.search(r"\b(graduate|entry|associate|trainee|fresher)\b", t):
        return "entry"
    return None


_EMPLOYMENT = {
    "full_time": {"full-time", "full time", "fulltime", "ft", "permanent", "regular"},
    "part_time": {"part-time", "part time", "parttime", "pt"},
    "contract": {"contract", "contractor", "freelance", "contract-to-hire"},
    "internship": {"internship", "intern"},
    "temporary": {"temporary", "temp", "seasonal"},
}


def normalize_employment_type(raw: str | None) -> str:
    key = (raw or "").strip().lower()
    for canon, values in _EMPLOYMENT.items():
        if key in values:
            return canon
    return "unknown"


@dataclass(frozen=True)
class NormalizedLocation:
    city: str | None
    country: str | None
    work_mode: str


_CITY_ALIASES = {"bangalore": "Bengaluru", "bombay": "Mumbai", "gurgaon": "Gurugram", "new delhi": "Delhi"}
_COUNTRIES = {
    "india": "India", "usa": "USA", "us": "USA", "united states": "USA", "uk": "UK",
    "united kingdom": "UK", "canada": "Canada", "germany": "Germany", "singapore": "Singapore",
}  # fmt: skip


def normalize_location(raw: str | None) -> NormalizedLocation:
    text = (raw or "").strip()
    if not text:
        return NormalizedLocation(None, None, "unknown")
    low = text.lower()
    mode = "onsite"
    if "remote" in low:
        mode = "remote"
    elif "hybrid" in low:
        mode = "hybrid"
    cleaned = re.sub(r"\b(remote|hybrid|on-?site)\b", " ", text, flags=re.IGNORECASE)
    cleaned = re.sub(r"[()\[\]]", " ", cleaned)
    parts = [p.strip(" -–—|/") for p in cleaned.split(",")]
    parts = [p for p in (re.sub(r"\s+", " ", p).strip(" -–—|/") for p in parts) if p]
    city: str | None = None
    country: str | None = None
    if len(parts) == 1 and parts[0].lower() in _COUNTRIES:
        country = _COUNTRIES[parts[0].lower()]
    elif parts:
        city = _CITY_ALIASES.get(parts[0].lower(), parts[0])
        if len(parts) > 1:
            country = _COUNTRIES.get(parts[-1].lower(), parts[-1])
    return NormalizedLocation(city, country, mode)


def parse_experience(raw: str | None) -> tuple[int, int | None] | None:
    if not raw:
        return None
    t = raw.lower()
    if re.search(r"\b(fresher|entry[- ]level|no experience)\b", t):
        return (0, 0)
    if m := re.search(r"(\d+)\s*(?:-|–|to)\s*(\d+)", t):
        return (int(m[1]), int(m[2]))
    if m := re.search(r"(\d+)\s*\+", t):
        return (int(m[1]), None)
    if m := re.search(r"(\d+)\s*(?:years?|yrs?)", t):
        return (int(m[1]), int(m[1]))
    return None


_URL = re.compile(r"https?://\S+")


def clean_description(raw: str) -> str:
    if re.search(r"&lt;/?[a-z]", raw, re.IGNORECASE):  # some feeds double-encode their HTML
        raw = html.unescape(raw)
    text = re.sub(r"(?is)<(script|style).*?</\1>", " ", raw)
    text = re.sub(r"(?i)</(p|li|ul|ol|div|h[1-6]|tr)>|<br\s*/?>", "\n", text)
    text = re.sub(r"<[^>]+>", " ", text)
    text = _URL.sub("", html.unescape(text))
    lines = [re.sub(r"[ \t ]+", " ", ln).strip() for ln in text.splitlines()]
    out: list[str] = []
    for ln in lines:
        if ln or (out and out[-1]):
            out.append(ln)
    return "\n".join(out).strip()


@dataclass(frozen=True)
class SkillSplit:
    required: list[str]
    preferred: list[str]


_PREFERRED_HEAD = re.compile(
    r"^(nice to have|preferred( qualifications| skills)?|bonus( points)?|good to have|pluses|a plus)\s*:?$",
    re.IGNORECASE,
)
_REQUIRED_HEAD = re.compile(
    r"^(requirements?|qualifications?|what you('|’)ll need|must have|required( skills)?|"
    r"minimum qualifications|you have)\s*:?$",
    re.IGNORECASE,
)
_OTHER_HEAD = re.compile(
    r"^(about( us| the (role|job|team|company))?|responsibilities|what you('|’)ll do|benefits|"
    r"what we offer|perks)\s*:?$",
    re.IGNORECASE,
)


def extract_skills(description: str) -> SkillSplit:
    mode = "required"
    buckets: dict[str, list[str]] = {"required": [], "preferred": []}
    for line in description.splitlines():
        stripped = line.strip()
        if _PREFERRED_HEAD.match(stripped):
            mode = "preferred"
        elif _REQUIRED_HEAD.match(stripped) or _OTHER_HEAD.match(stripped):
            mode = "required"
        else:
            buckets[mode].append(stripped)
    required = find_skills("\n".join(buckets["required"]))
    preferred = find_skills("\n".join(buckets["preferred"])) - required
    return SkillSplit(sorted(required), sorted(preferred))


_TRACKING = re.compile(r"^(utm_.*|gclid|fbclid|mc_cid|mc_eid)$", re.IGNORECASE)


def canonicalize_url(url: str) -> str:
    parts = urlsplit(url.strip())
    query = sorted((k, v) for k, v in parse_qsl(parts.query) if not _TRACKING.match(k))
    path = parts.path.rstrip("/") or "/"
    return urlunsplit((parts.scheme.lower(), parts.netloc.lower(), path, urlencode(query), ""))


def url_hash(canonical_url: str) -> str:
    return hashlib.sha256(canonical_url.encode()).hexdigest()


_CORP_SUFFIX = {"inc", "llc", "ltd", "pvt", "corp", "corporation", "limited", "gmbh", "plc"}


def _norm_words(text: str) -> str:
    return " ".join(re.sub(r"[^a-z0-9 ]+", " ", text.lower()).split())


def dedupe_key(company: str, title: str, location: str | None) -> str:
    words = _norm_words(company).split()
    while len(words) > 1 and words[-1] in _CORP_SUFFIX:
        words.pop()
    loc = normalize_location(location)
    raw = "|".join(
        [
            " ".join(words),
            _norm_words(title),
            _norm_words(f"{loc.city or ''} {loc.country or ''}"),
            loc.work_mode,
        ]
    )
    return hashlib.sha256(raw.encode()).hexdigest()
