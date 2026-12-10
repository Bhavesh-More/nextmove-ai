import re
import threading
from typing import Any, Protocol

from app.models import Job

EMBEDDING_DIM = 384


class Embedder(Protocol):
    dim: int
    model_name: str

    def embed(self, texts: list[str]) -> list[list[float]]: ...


class SentenceTransformerEmbedder:
    """Local embeddings, independent from the LLM provider. Model loads lazily on first use."""

    dim = EMBEDDING_DIM

    def __init__(self, model_name: str) -> None:
        self.model_name = model_name
        self._model: Any = None
        self._lock = threading.Lock()

    def _load(self) -> Any:
        with self._lock:
            if self._model is None:
                from sentence_transformers import SentenceTransformer

                self._model = SentenceTransformer(self.model_name)
            return self._model

    def embed(self, texts: list[str]) -> list[list[float]]:
        model = self._model or self._load()
        vectors = model.encode(texts, normalize_embeddings=True, show_progress_bar=False)
        return [[float(x) for x in v] for v in vectors]


_DEMO_HEADER = re.compile(r"^\[DEMONSTRATION LISTING[^\]]*\]\s*", re.IGNORECASE)

# Bump when job_embedding_text changes: stored embeddings carry this stamp and are regenerated on mismatch.
EMBEDDING_TEXT_VERSION = "fmt2"
LEAD_CHARS = 300


def embedding_stamp(model_name: str) -> str:
    return f"{model_name}|{EMBEDDING_TEXT_VERSION}"


def job_embedding_text(job: Job) -> str:
    """Focused text: title + required skills + the lead of the description.

    Measured on the benchmark (MiniLM, pure vector nDCG@10): title+all skills+full body 0.868,
    title+required skills+first 300 chars 0.935. Long bodies and preferred skills dilute the vector.
    """
    body = " ".join(_DEMO_HEADER.sub("", job.description).split())[:LEAD_CHARS]
    skills = ", ".join(job.required_skills)
    return f"{job.title}. Skills: {skills}. {body}"
