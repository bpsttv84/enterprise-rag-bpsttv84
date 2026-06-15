from src.llm.router import LLMRouter
from src.llm.types import LLMResponse


class FakeClient:
    def __init__(self, label):
        self.label = label
        self.called = False

    async def generate(self, prompt, system="", max_tokens=1000):
        self.called = True
        return LLMResponse(text=f"{self.label}-ans", model=self.label)


def _router():
    return LLMRouter(FakeClient("ollama"), FakeClient("gemini"), simple_max_len=100)


def test_classify_simple():
    assert _router().classify_complexity("що таке RAG?") == "simple"


def test_classify_complex_by_keyword():
    r = _router()
    assert r.classify_complexity("порівняй два підходи") == "complex"


def test_classify_complex_by_length():
    r = _router()
    long_q = "розкажи детально про " + "слово " * 40
    assert r.classify_complexity(long_q) == "complex"


async def test_generate_routes_simple_to_ollama():
    r = _router()
    resp, complexity = await r.generate("коротке питання?", "контекст")
    assert complexity == "simple"
    assert resp.text == "ollama-ans"
    assert r._ollama.called and not r._gemini.called


async def test_generate_routes_complex_to_gemini():
    r = _router()
    resp, complexity = await r.generate("порівняй переваги та недоліки", "контекст")
    assert complexity == "complex"
    assert resp.text == "gemini-ans"
    assert r._gemini.called and not r._ollama.called
