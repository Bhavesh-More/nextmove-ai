"""Deterministically generate clearly-labelled FICTIONAL demonstration jobs.

Run: uv run python scripts/generate_demo_jobs.py
Output: app/ingestion/fixtures/demo_jobs.json  (committed; regenerate only deliberately)
"""

import json
import random
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "app" / "ingestion" / "fixtures" / "demo_jobs.json"

COMPANIES = [
    "Northwind Demo Labs", "Lumen Demo Works", "Paperkite Demo Co", "Orchid Demo Systems",
    "Basalt Demo Analytics", "Quillpoint Demo", "Harbor Demo Cloud", "Saffron Demo Tech",
    "Tidepool Demo AI", "Marigold Demo Studio", "Cobalt Demo Payments", "Fernhill Demo Health",
]  # fmt: skip
LOCATIONS = [
    "Pune, India", "Bengaluru, India", "Mumbai, India", "Hyderabad, India", "Delhi, India",
    "Remote - India", "Hybrid - Pune", "Hybrid - Bengaluru", "Remote", "Chennai, India",
]  # fmt: skip

# role -> (title variants, intro phrasings, responsibilities, required, preferred)
ROLES = {
    "backend": (
        ["Backend Engineer", "Backend Developer", "Software Engineer - Backend", "API Engineer"],
        ["design and run server-side services", "build the APIs behind our product"],
        ["Design RESTful APIs and data models", "Write automated tests and review code"],
        ["python", "fastapi", "postgresql", "docker", "rest"],
        ["redis", "kafka", "aws", "celery"],
    ),
    "frontend": (
        ["Frontend Engineer", "React Developer", "UI Engineer"],
        ["craft fast, accessible web interfaces", "own the browser experience end to end"],
        ["Build responsive components", "Improve performance and accessibility"],
        ["react", "typescript", "javascript", "html", "css"],
        ["next.js", "tailwind", "figma", "graphql"],
    ),
    "fullstack": (
        ["Full Stack Engineer", "Full Stack Developer", "Software Engineer - Web"],
        ["ship features across the stack", "work from database to pixel"],
        ["Deliver features end to end", "Collaborate with design and product"],
        ["javascript", "node.js", "react", "sql", "git"],
        ["typescript", "docker", "aws"],
    ),
    "data_analyst": (
        ["Data Analyst", "Business Analyst - Data", "Analytics Associate"],
        ["turn raw data into decisions", "analyse product and business metrics"],
        ["Build dashboards and reports", "Analyse experiments and trends"],
        ["sql", "excel", "data analysis", "statistics", "python"],
        ["tableau", "power bi", "pandas"],
    ),
    "data_engineer": (
        ["Data Engineer", "Analytics Engineer", "ETL Developer"],
        ["build reliable data pipelines", "move and model data at scale"],
        ["Build and monitor batch pipelines", "Model warehouse tables"],
        ["python", "sql", "airflow", "spark", "postgresql"],
        ["kafka", "dbt", "aws", "docker"],
    ),
    "ml": (
        ["Machine Learning Engineer", "ML Engineer", "Applied Scientist"],
        ["train and deploy predictive models", "put machine learning into production"],
        ["Train and evaluate models", "Deploy and monitor inference services"],
        ["python", "machine learning", "pytorch", "pandas", "scikit-learn"],
        ["docker", "aws", "nlp", "deep learning"],
    ),
    "genai": (
        ["Generative AI Engineer", "LLM Application Engineer", "AI Engineer"],
        ["build products on top of large language models", "create retrieval and agent workflows"],
        ["Build retrieval-augmented generation pipelines", "Evaluate and monitor LLM output quality"],
        ["python", "llm", "langchain", "nlp", "fastapi"],
        ["pytorch", "docker", "postgresql"],
    ),
    "devops": (
        ["DevOps Engineer", "Site Reliability Engineer", "Cloud Engineer"],
        ["keep our platform fast and reliable", "automate infrastructure and delivery"],
        ["Automate deployments", "Monitor systems and respond to incidents"],
        ["docker", "kubernetes", "linux", "aws", "ci/cd"],
        ["terraform", "python", "azure"],
    ),
    "mobile": (
        ["Flutter Developer", "Mobile App Developer", "Mobile Engineer"],
        ["build polished mobile apps", "ship app features to iOS and Android"],
        ["Build mobile features", "Integrate REST APIs and manage state"],
        ["flutter", "dart", "rest", "git", "android"],
        ["ios", "kotlin", "react native"],
    ),
    "qa": (
        ["QA Engineer", "Software Test Engineer", "SDET"],
        ["protect product quality with automation", "design test strategy and automation"],
        ["Write automated test suites", "Triage and report defects"],
        ["testing", "python", "sql", "git", "agile"],
        ["docker", "ci/cd", "javascript"],
    ),
    "designer": (
        ["Product Designer", "UI/UX Designer", "UX Designer"],
        ["design intuitive product experiences", "research and design user flows"],
        ["Create wireframes and prototypes", "Run usability research"],
        ["figma", "ui/ux", "communication", "html", "css"],
        ["agile", "javascript"],
    ),
}
LEVELS = [
    ("Intern", "internship", "Fresher", "intern"),
    ("Junior", "full_time", "0-2 years", "junior"),
    ("", "full_time", "2-4 years", "mid"),
    ("Senior", "full_time", "5+ years", "senior"),
]
TYPE_LABEL = {"internship": "Internship", "full_time": "Full-time", "contract": "Contract"}


def main() -> None:
    rng = random.Random(20260101)
    jobs = []
    n = 0
    for role, (titles, intros, duties, req, pref) in ROLES.items():
        for company in rng.sample(COMPANIES, 10):
            prefix, emp, exp, _ = rng.choice(LEVELS)
            base = rng.choice(titles)
            title = f"{prefix} {base}".strip() if not prefix == "Intern" else f"{base} Intern"
            req_n = rng.randint(3, len(req))
            req_s = rng.sample(req, req_n)
            pref_s = rng.sample(pref, rng.randint(1, len(pref)))
            n += 1
            employment = emp if rng.random() > 0.08 else "contract"
            jobs.append(
                {
                    "id": f"demo-{n:03d}",
                    "title": title,
                    "company": company,
                    "location": rng.choice(LOCATIONS),
                    "employment_type": TYPE_LABEL[employment],
                    "experience": exp,
                    "salary_min": None if emp == "internship" else rng.choice([6, 8, 12, 18, 25]) * 100000,
                    "salary_currency": "INR",
                    "url": f"https://demo.nextmove.invalid/jobs/demo-{n:03d}",
                    "posted_at": f"2026-0{rng.randint(1, 2)}-{rng.randint(10, 28)}",
                    "description": (
                        "[DEMONSTRATION LISTING - fictional job, not a real opening]\n"
                        f"About the role\nAt {company} you will {rng.choice(intros)}.\n\n"
                        "Responsibilities\n"
                        + "\n".join(f"- {d}" for d in duties)
                        + "\n\nRequirements\n"
                        + "\n".join(f"- Working knowledge of {s}" for s in req_s)
                        + "\n\nNice to have\n"
                        + "\n".join(f"- Exposure to {s}" for s in pref_s)
                    ),
                    "role_family": role,
                }
            )
    OUT.write_text(
        json.dumps(
            {
                "notice": "Demonstration data. Every listing is fictional and generated by "
                "scripts/generate_demo_jobs.py; none describes a real opening.",
                "jobs": jobs,
            },
            indent=1,
        )
        + "\n"
    )
    print(f"wrote {len(jobs)} jobs to {OUT}")


if __name__ == "__main__":
    main()
