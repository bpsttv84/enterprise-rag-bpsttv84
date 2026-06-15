"""BM25 sparse search. # Lesson 7 — Hybrid search: dense + sparse (keyword)"""
from rank_bm25 import BM25Okapi


def _tokenize(text: str) -> list[str]:
    return text.lower().split()


class BM25Index:
    """Простой BM25-индекс в памяти над корпусом (chunk_id, text)."""

    def __init__(self) -> None:
        self._ids: list[str] = []
        self._texts: dict[str, str] = {}
        self._departments: dict[str, str] = {}  # chunk_id -> department (для namespace-фільтра)
        self._bm25: BM25Okapi | None = None

    def build(self, items: list[tuple]) -> None:
        """items: (chunk_id, text) або (chunk_id, text, department)."""
        self._ids = [it[0] for it in items]
        self._texts = {it[0]: it[1] for it in items}
        self._departments = {it[0]: (it[2] if len(it) > 2 else "") for it in items}
        corpus = [_tokenize(it[1]) for it in items]
        self._bm25 = BM25Okapi(corpus) if corpus else None

    def text_of(self, chunk_id: str) -> str:
        return self._texts.get(chunk_id, "")

    def search(
        self, query: str, top_k: int = 50, department: str | None = None
    ) -> list[tuple[str, float]]:
        if self._bm25 is None:
            return []
        scores = self._bm25.get_scores(_tokenize(query))
        ranked = sorted(zip(self._ids, scores), key=lambda x: x[1], reverse=True)
        if department:  # namespace-ізоляція і для sparse-гілки
            ranked = [(cid, sc) for cid, sc in ranked if self._departments.get(cid, "") == department]
        return [(cid, float(score)) for cid, score in ranked[:top_k]]
