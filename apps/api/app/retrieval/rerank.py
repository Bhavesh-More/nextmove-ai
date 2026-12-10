import threading
from typing import Any, Protocol


class Reranker(Protocol):
    def rerank(self, query: str, docs: list[str]) -> list[float]: ...


class CrossEncoderReranker:
    def __init__(self, model_name: str) -> None:
        self.model_name = model_name
        self._model: Any = None
        self._lock = threading.Lock()

    def rerank(self, query: str, docs: list[str]) -> list[float]:
        with self._lock:
            if self._model is None:
                from sentence_transformers import CrossEncoder

                self._model = CrossEncoder(self.model_name)
        scores = self._model.predict([(query, d) for d in docs], show_progress_bar=False)
        return [float(s) for s in scores]
