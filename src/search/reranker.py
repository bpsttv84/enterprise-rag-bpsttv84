"""Cross-encoder reranking. # Lesson 7 — Reranking: bi-encoder -> cross-encoder, top-50 -> top-5

Модель (sentence-transformers CrossEncoder) грузится лениво при первом вызове;
для тестов модель инъектируется (любой объект с .predict(pairs) -> list[float]).
"""
import structlog

log = structlog.get_logger()


class BGEReranker:
    def __init__(self, model_name: str = "BAAI/bge-reranker-v2-m3", model=None) -> None:
        self._model_name = model_name
        self._model = model

    def _ensure_model(self):
        if self._model is None:
            from sentence_transformers import CrossEncoder  # ленивый тяжёлый импорт

            log.info("loading_reranker", model=self._model_name)
            self._model = CrossEncoder(self._model_name)
        return self._model

    def rerank(
        self, query: str, candidates: list[tuple[str, str]], top_k: int = 5
    ) -> list[tuple[str, float]]:
        """candidates: list[(chunk_id, text)] -> отсортированные [(chunk_id, score)] top_k."""
        if not candidates:
            return []
        model = self._ensure_model()
        pairs = [(query, text) for _, text in candidates]
        scores = model.predict(pairs)
        ranked = sorted(
            zip((cid for cid, _ in candidates), scores),
            key=lambda x: x[1],
            reverse=True,
        )
        return [(cid, float(score)) for cid, score in ranked[:top_k]]
