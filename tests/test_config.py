from config import Settings


def test_defaults():
    # _env_file=None — перевіряємо саме дефолти коду, незалежно від локального .env
    s = Settings(_env_file=None)
    assert s.EMBEDDING_DIM == 3072
    assert s.EMBEDDING_MODEL == "gemini-embedding-001"
    assert s.COLLECTION_NAME == "enterprise_docs_gemini_emb001_v1"
    assert s.FORCE_LOCAL_LLM is True
    assert s.TOP_K_RERANK == 5
    assert s.RRF_K == 60
    assert 0 < s.CHUNK_OVERLAP < s.CHUNK_SIZE


def test_env_override(monkeypatch):
    monkeypatch.setenv("OLLAMA_MODEL", "qwen2.5:14b")
    monkeypatch.setenv("TOP_K_RERANK", "8")
    s = Settings()
    assert s.OLLAMA_MODEL == "qwen2.5:14b"
    assert s.TOP_K_RERANK == 8
