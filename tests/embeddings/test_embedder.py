import pytest

from src.embeddings.embedder import Embedder


class FakeBackend:
    def __init__(self):
        self.received: list[list[str]] = []

    def embed(self, texts):
        self.received.append(texts)
        return [[float(len(t)), 0.0, 0.0] for t in texts]


class FlakyBackend:
    def __init__(self, fail_times):
        self.fail_times = fail_times
        self.calls = 0

    def embed(self, texts):
        self.calls += 1
        if self.calls <= self.fail_times:
            raise RuntimeError("api down")
        return [[1.0] for _ in texts]


def test_embed_text():
    emb = Embedder(FakeBackend())
    assert emb.embed_text("abcd") == [4.0, 0.0, 0.0]


def test_embed_batch_empty():
    assert Embedder(FakeBackend()).embed_batch([]) == []


def test_truncation():
    backend = FakeBackend()
    emb = Embedder(backend, max_chars=5)
    emb.embed_text("x" * 100)
    assert len(backend.received[0][0]) == 5  # обрезано до max_chars


def test_retry_then_success():
    emb = Embedder(FlakyBackend(fail_times=2), retries=3, sleep=lambda _: None)
    assert emb.embed_text("q") == [1.0]


def test_retry_exhausted_raises():
    emb = Embedder(FlakyBackend(fail_times=5), retries=3, sleep=lambda _: None)
    with pytest.raises(RuntimeError):
        emb.embed_text("q")
