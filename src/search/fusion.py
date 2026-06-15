"""Reciprocal Rank Fusion. # Lesson 7 — RRF: combining dense and sparse rankings"""


def reciprocal_rank_fusion(
    dense_results: list[tuple[str, float]],
    sparse_results: list[tuple[str, float]],
    k: int = 60,
) -> list[tuple[str, float]]:
    """Слить два ранжированных списка (chunk_id, score) в единый рейтинг по формуле RRF.

    RRF: score(d) = sum over rankings of 1 / (k + rank), rank 1-based.
    Сами входные score не используются — только позиции (ранги).
    """
    scores: dict[str, float] = {}
    for ranking in (dense_results, sparse_results):
        for rank, (chunk_id, _score) in enumerate(ranking, start=1):
            scores[chunk_id] = scores.get(chunk_id, 0.0) + 1.0 / (k + rank)
    return sorted(scores.items(), key=lambda item: item[1], reverse=True)
