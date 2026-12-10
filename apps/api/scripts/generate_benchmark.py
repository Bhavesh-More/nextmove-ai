"""Generate the SYNTHETIC evaluation benchmark (personas + relevance rule).

Labels are RULE-DERIVED from the demo-job `role_family` and the adjacency table below. They are NOT
human-reviewed judgments. Run: PYTHONPATH=. uv run python scripts/generate_benchmark.py
"""

import json
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "app" / "evaluation" / "data" / "benchmark_v1.json"

ADJACENT = {
    "backend": {"fullstack": 2, "data_engineer": 1, "devops": 1, "genai": 1},
    "frontend": {"fullstack": 2, "mobile": 1, "designer": 1},
    "fullstack": {"backend": 2, "frontend": 2, "mobile": 1},
    "data_analyst": {"data_engineer": 2, "ml": 1},
    "data_engineer": {"data_analyst": 2, "backend": 1, "ml": 1},
    "ml": {"genai": 2, "data_engineer": 1, "data_analyst": 1},
    "genai": {"ml": 2, "backend": 1},
    "devops": {"backend": 1, "qa": 1},
    "mobile": {"frontend": 1, "fullstack": 1},
    "qa": {"backend": 1, "devops": 1},
    "designer": {"frontend": 1},
}
CORE = {
    "backend": ["python", "fastapi", "postgresql", "docker"],
    "frontend": ["react", "typescript", "javascript", "css"],
    "fullstack": ["javascript", "node.js", "react", "sql"],
    "data_analyst": ["sql", "excel", "statistics", "python"],
    "data_engineer": ["python", "sql", "airflow", "spark"],
    "ml": ["python", "machine learning", "pytorch", "pandas"],
    "genai": ["python", "llm", "langchain", "fastapi"],
    "devops": ["docker", "kubernetes", "linux", "aws"],
    "mobile": ["flutter", "dart", "rest", "android"],
    "qa": ["testing", "python", "sql", "agile"],
    "designer": ["figma", "ui/ux", "css", "communication"],
}
TITLE = {
    "backend": "Backend Engineer", "frontend": "Frontend Engineer", "fullstack": "Full Stack Engineer",
    "data_analyst": "Data Analyst", "data_engineer": "Data Engineer", "ml": "Machine Learning Engineer",
    "genai": "Generative AI Engineer", "devops": "DevOps Engineer", "mobile": "Mobile App Developer",
    "qa": "QA Engineer", "designer": "Product Designer",
}  # fmt: skip
INTENT = {
    "backend": "design the server-side services and APIs behind a product",
    "frontend": "make websites look great and respond quickly in the browser",
    "fullstack": "own features from the database to the browser screen",
    "data_analyst": "turn numbers into charts that executives understand",
    "data_engineer": "build pipelines that move and clean company data",
    "ml": "teach computers to predict outcomes from data",
    "genai": "create chat assistants using large language models",
    "devops": "keep servers running smoothly and automate our releases",
    "mobile": "build apps people install on their phones",
    "qa": "check that software works before customers see it",
    "designer": "design intuitive screens and research how users behave",
}  # fmt: skip


def main() -> None:
    personas = []
    for fam in CORE:
        for variant, (level, query) in enumerate(
            [("junior", f"{TITLE[fam]} {' '.join(CORE[fam][:3])}"), ("entry", INTENT[fam])]
        ):
            personas.append(
                {
                    "id": f"{fam}-{'title' if variant == 0 else 'intent'}",
                    "family": fam,
                    "headline": f"Aspiring {TITLE[fam]}",
                    "experience_level": level,
                    "skills": CORE[fam],
                    "interests": [TITLE[fam].lower()],
                    "query": query,
                }
            )
    data = {
        "version": "benchmark_v1",
        "notice": "SYNTHETIC benchmark. Relevance labels are rule-derived (same family=3, adjacent=table, else 0) "
        "from generated demo jobs. Nothing here is human-reviewed.",
        "grades": {"same_family": 3, "adjacent": "see adjacency", "other": 0},
        "adjacency": ADJACENT,
        "personas": personas,
    }
    OUT.write_text(json.dumps(data, indent=1) + "\n")
    print(f"wrote {len(personas)} personas")


if __name__ == "__main__":
    main()
