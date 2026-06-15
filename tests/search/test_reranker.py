from src.search.reranker import BGEReranker


class FakeModel:
    """Возвращает score = длина текста (чем длиннее, тем релевантнее) — детерминизм для теста."""

    def predict(self, pairs):
        return [float(len(text)) for _query, text in pairs]


def test_rerank_orders_by_score_and_truncates():
    reranker = BGEReranker(model=FakeModel())
    candidates = [("a", "x"), ("b", "xxxxx"), ("c", "xxx")]
    res = reranker.rerank("q", candidates, top_k=2)
    assert [cid for cid, _ in res] == ["b", "c"]  # по убыванию длины
    assert len(res) == 2


def test_rerank_empty():
    assert BGEReranker(model=FakeModel()).rerank("q", [], top_k=5) == []
