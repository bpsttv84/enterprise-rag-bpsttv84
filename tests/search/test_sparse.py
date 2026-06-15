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


def test_bm25_filters_by_department():
    idx = BM25Index()
    idx.build([
        ("c1", "політика відпусток", "hr"),
        ("c2", "політика відпусток", "legal"),
        ("c3", "політика відпусток", "hr"),
    ])
    res = idx.search("відпустка", top_k=10, department="hr")
    ids = {cid for cid, _ in res}
    assert ids == {"c1", "c3"}  # legal-чанк відфільтровано (namespace-ізоляція)


def test_bm25_no_department_returns_all():
    idx = BM25Index()
    idx.build([("c1", "відпустка", "hr"), ("c2", "відпустка", "legal")])
    assert len(idx.search("відпустка", top_k=10)) == 2
