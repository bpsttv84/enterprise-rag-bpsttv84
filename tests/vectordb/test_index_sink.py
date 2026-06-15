from qdrant_client import QdrantClient

from src.embeddings.embedder import Embedder
from src.preprocessing.metadata import build_metadata
from src.vectordb.index_sink import QdrantIndexSink
from src.vectordb.qdrant_client import QdrantWrapper

DIM = 3


class FakeBackend:
    def embed(self, texts):
        return [[1.0, 0.0, 0.0] for _ in texts]


def test_sink_embeds_and_indexes():
    qdrant = QdrantWrapper("sink_docs", DIM, QdrantClient(location=":memory:"))
    qdrant.ensure_collection()
    sink = QdrantIndexSink(Embedder(FakeBackend()), qdrant)

    meta = build_metadata("doc.pdf", "hr", 0, 1, "recursive", 0, char_count=5)
    sink.consume("привіт світ", meta)

    res = qdrant.search([1.0, 0.0, 0.0], top_k=5)
    assert len(res) == 1
    assert res[0].text == "привіт світ"
    assert res[0].payload["department"] == "hr"
    assert res[0].payload["source_file"] == "doc.pdf"
