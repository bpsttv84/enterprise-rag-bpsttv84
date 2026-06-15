from src.search.sparse import BM25Index


def test_bm25_ranks_keyword_match_first():
    idx = BM25Index()
    idx.build([
        ("c1", "політика відпусток та лікарняних у компанії"),
        ("c2", "налаштування серверів та мережі"),
        ("c3", "відпустка оформлюється через HR-портал"),
    ])
    res = idx.search("відпустка", top_k=3)
    assert res[0][0] in {"c1", "c3"}  # релевантные по ключевому слову — впереди
    assert res[0][1] > 0


def test_bm25_empty_index_returns_empty():
    assert BM25Index().search("query") == []
