from src.llm.gemini_client import GeminiClient


class _FakeResp:
    def __init__(self, text):
        self.text = text


class _FakeModels:
    def generate_content(self, model, contents, config):
        return _FakeResp(f"{model}::{contents[:5]}")


class FakeGenaiClient:
    def __init__(self):
        self.models = _FakeModels()


async def test_generate_uses_flash_model():
    gc = GeminiClient("key", "gemini-2.0-flash", "gemini-2.5-pro", client=FakeGenaiClient())
    r = await gc.generate("hello world", "sys")
    assert r.model == "gemini-2.0-flash"
    assert "gemini-2.0-flash" in r.text


async def test_generate_pro_uses_pro_model():
    gc = GeminiClient("key", "gemini-2.0-flash", "gemini-2.5-pro", client=FakeGenaiClient())
    r = await gc.generate_pro("judge this")
    assert r.model == "gemini-2.5-pro"
