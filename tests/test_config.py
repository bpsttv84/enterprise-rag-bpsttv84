from config import Settings


def test_defaults():
    s = Settings()
    assert s.EMBEDDING_DIM == 768
    assert s.EMBEDDING_MODEL == "text-embedding-004"
    assert s.COLLECTION_NAME == "enterprise_docs_gemini_te004_v1"
    assert s.TOP_K_RERANK == 5
    assert s.RRF_K == 60
    assert 0 < s.CHUNK_OVERLAP < s.CHUNK_SIZE


def test_env_override(monkeypatch):
    monkeypatch.setenv("OLLAMA_MODEL", "qwen2.5:14b")
    monkeypatch.setenv("TOP_K_RERANK", "8")
    s = Settings()
    assert s.OLLAMA_MODEL == "qwen2.5:14b"
    assert s.TOP_K_RERANK == 8
