"""Canonical skill vocabulary with aliases. Shared by ingestion, scoring and retrieval."""

import re

# canonical -> aliases (matched case-insensitively unless listed in CASE_SENSITIVE)
SKILLS: dict[str, list[str]] = {
    "python": ["python"],
    "java": ["java"],
    "javascript": ["javascript", "js", "ecmascript"],
    "typescript": ["typescript"],
    "go": ["golang", "Go"],
    "rust": ["rust"],
    "c++": ["c++"],
    "c#": ["c#"],
    "kotlin": ["kotlin"],
    "swift": ["swift"],
    "dart": ["dart"],
    "ruby": ["ruby"],
    "php": ["php"],
    "scala": ["scala"],
    "sql": ["sql"],
    "postgresql": ["postgresql", "postgres"],
    "mysql": ["mysql"],
    "mongodb": ["mongodb", "mongo"],
    "redis": ["redis"],
    "elasticsearch": ["elasticsearch"],
    "kafka": ["kafka"],
    "rabbitmq": ["rabbitmq"],
    "celery": ["celery"],
    "fastapi": ["fastapi"],
    "django": ["django"],
    "flask": ["flask"],
    "spring": ["spring boot", "spring"],
    "node.js": ["node.js", "nodejs", "node"],
    "express": ["express.js", "express"],
    "react": ["react", "react.js", "reactjs"],
    "next.js": ["next.js", "nextjs"],
    "vue": ["vue", "vue.js"],
    "angular": ["angular"],
    "html": ["html", "html5"],
    "css": ["css", "css3"],
    "tailwind": ["tailwind", "tailwind css"],
    "flutter": ["flutter"],
    "react native": ["react native"],
    "android": ["android"],
    "ios": ["ios"],
    "docker": ["docker"],
    "kubernetes": ["kubernetes", "k8s"],
    "terraform": ["terraform"],
    "aws": ["aws", "amazon web services"],
    "gcp": ["gcp", "google cloud"],
    "azure": ["azure"],
    "linux": ["linux"],
    "git": ["git"],
    "ci/cd": ["ci/cd", "cicd"],
    "graphql": ["graphql"],
    "rest": ["REST", "restful", "rest api", "rest apis"],
    "machine learning": ["machine learning", "ml"],
    "deep learning": ["deep learning"],
    "nlp": ["nlp", "natural language processing"],
    "pytorch": ["pytorch"],
    "tensorflow": ["tensorflow"],
    "scikit-learn": ["scikit-learn", "sklearn"],
    "pandas": ["pandas"],
    "numpy": ["numpy"],
    "spark": ["spark", "pyspark"],
    "airflow": ["airflow"],
    "dbt": ["dbt"],
    "tableau": ["tableau"],
    "power bi": ["power bi", "powerbi"],
    "excel": ["excel"],
    "statistics": ["statistics"],
    "data analysis": ["data analysis", "data analytics"],
    "langchain": ["langchain"],
    "llm": ["llm", "llms", "large language models"],
    "figma": ["figma"],
    "ui/ux": ["ui/ux", "ux design"],
    "testing": ["pytest", "unit testing", "jest", "selenium"],
    "agile": ["agile", "scrum"],
    "communication": ["communication skills"],
}

CASE_SENSITIVE = {"Go", "REST"}  # words that are also ordinary English ("the rest of the team")

_ALIAS_TO_CANON: dict[str, str] = {}
_PATTERNS: list[tuple[str, re.Pattern[str]]] = []

for canon, aliases in SKILLS.items():
    for alias in aliases:
        _ALIAS_TO_CANON.setdefault(alias.lower(), canon)
        flags = 0 if alias in CASE_SENSITIVE else re.IGNORECASE
        # boundaries that treat + # . as part of a token (c++, c#, node.js) but not trailing '.'
        pat = re.compile(rf"(?<![\w+#.]){re.escape(alias)}(?![\w+#]|\.\w)", flags)
        _PATTERNS.append((canon, pat))


def canonical_skill(name: str) -> str:
    key = name.strip().lower()
    return _ALIAS_TO_CANON.get(key, key)


def find_skills(text: str) -> set[str]:
    return {canon for canon, pat in _PATTERNS if pat.search(text)}
