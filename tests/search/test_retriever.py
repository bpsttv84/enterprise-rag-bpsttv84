from src.search.reranker import BGEReranker
from src.search.retriever import HybridRetriever
from src.search.sparse import BM25Index
from src.vectordb.qdrant_client import ScoredChunk


class FakeEmbedder:
    def embed_text(self, q):
        return [1.0, 0.0, 0.0]


class FakeQdrant:
    def __init__(self, chunks):
        self._chunks = chunks

    def search(self, vec, department, top_k):
        return self._chunks


class FakeRerankModel:
    def predict(self, pairs):
        return [float(len(text)) for _query, text in pairs]


def test_retrieve_merges_dense_sparse_and_reranks():
    dense = [
        ScoredChunk("c1", 0.9, "коротко", {}),
        ScoredChunk("c2", 0.8, "набагато довший текст тут", {}),
    ]
    bm25 = BM25Index()
    bm25.build([("c2", "набагато довший текст тут"), ("c3", "третій унікальний текст про щось довге")])
    retriever = HybridRetriever(
        FakeEmbedder(), FakeQdrant(dense), bm25, BGEReranker(model=FakeRerankModel()), top_k_rerank=2
    )
    res = retriever.retrieve("запит")
    assert len(res) == 2
    ids = {c.chunk_id for c in res}
    assert ids <= {"c1", "c2", "c3"}
    # reranker сортирует по длине → самый длинный первым; c3 пришёл только из sparse, текст разрешён
    assert all(c.text for c in res)
