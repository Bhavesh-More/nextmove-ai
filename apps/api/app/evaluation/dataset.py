import json
from dataclasses import dataclass, field
from functools import cache
from pathlib import Path
from typing import Any

from app.ingestion.fixtures import DEMO_JOBS_PATH

BENCHMARK_PATH = Path(__file__).parent / "data" / "benchmark_v1.json"


@dataclass(frozen=True)
class Persona:
    id: str
    family: str
    headline: str
    experience_level: str
    skills: tuple[str, ...]
    interests: tuple[str, ...]
    query: str


@dataclass
class BenchmarkDataset:
    version: str
    notice: str
    personas: list[Persona]
    adjacency: dict[str, dict[str, int]]
    job_family: dict[str, str]  # demo job external id -> role family
    families: set[str] = field(default_factory=set)

    def grade(self, persona_family: str, job_family: str) -> int:
        """Rule-derived relevance: same family = 3, documented adjacency = 1..2, otherwise 0."""
        if persona_family == job_family:
            return 3
        return int(self.adjacency.get(persona_family, {}).get(job_family, 0))

    def stats(self) -> dict[str, Any]:
        jobs = len(self.job_family)
        return {
            "version": self.version,
            "personas": len(self.personas),
            "jobs": jobs,
            "judged_pairs": len(self.personas) * jobs,
            "human_reviewed_pairs": 0,
            "labelling": "rule-derived from generated role families; not human-reviewed",
        }


@cache
def load_benchmark() -> BenchmarkDataset:
    raw = json.loads(BENCHMARK_PATH.read_text())
    jobs = json.loads(DEMO_JOBS_PATH.read_text())["jobs"]
    personas = [
        Persona(
            id=p["id"], family=p["family"], headline=p["headline"], experience_level=p["experience_level"],
            skills=tuple(p["skills"]), interests=tuple(p["interests"]), query=p["query"],
        )
        for p in raw["personas"]
    ]  # fmt: skip
    job_family = {j["id"]: j["role_family"] for j in jobs}
    return BenchmarkDataset(
        version=raw["version"], notice=raw["notice"], personas=personas, adjacency=raw["adjacency"],
        job_family=job_family, families=set(job_family.values()),
    )  # fmt: skip
