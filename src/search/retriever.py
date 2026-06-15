"""Hybrid retrieval: dense + sparse -> RRF -> rerank. # Lesson 7 — full query pipeline"""
from dataclasses import dataclass

from src.search.fusion import reciprocal_rank_fusion


@dataclass
class RetrievedChunk:
    chunk_id: str
    text: str
    score: float


class HybridRetriever:
    def __init__(
        self,
        embedder,
        qdrant,
        bm25,
        reranker,
        top_k_dense: int = 50,
        top_k_sparse: int = 50,
        top_k_rerank: int = 5,
        rrf_k: int = 60,
    ) -> None:
        self._embedder = embedder
        self._qdrant = qdrant
        self._bm25 = bm25
        self._reranker = reranker
        self._top_k_dense = top_k_dense
        self._top_k_sparse = top_k_sparse
        self._top_k_rerank = top_k_rerank
        self._rrf_k = rrf_k

    def retrieve(self, query: str, department: str | None = None) -> list[RetrievedChunk]:
        q_vec = self._embedder.embed_text(query)
        dense = self._qdrant.search(q_vec, department, self._top_k_dense)
        sparse = self._bm25.search(query, self._top_k_sparse)

        text_map: dict[str, str] = {c.chunk_id: c.text for c in dense}
        for cid, _ in sparse:
            text_map.setdefault(cid, self._bm25.text_of(cid))

        dense_ranking = [(c.chunk_id, c.score) for c in dense]
        fused = reciprocal_rank_fusion(dense_ranking, sparse, self._rrf_k)

        candidates = [(cid, text_map.get(cid, "")) for cid, _ in fused]
        reranked = self._reranker.rerank(query, candidates, self._top_k_rerank)
        return [RetrievedChunk(cid, text_map.get(cid, ""), score) for cid, score in reranked]
