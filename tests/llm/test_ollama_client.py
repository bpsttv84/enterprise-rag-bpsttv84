import httpx

from src.llm.ollama_client import OllamaClient


async def test_generate_parses_response():
    def handler(request):
        return httpx.Response(200, json={"response": "привіт", "eval_count": 7})

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    oc = OllamaClient("http://localhost:11434", "llama3.1:8b", client=client)
    r = await oc.generate("hi", "sys")
    assert r.text == "привіт"
    assert r.tokens_used == 7
    assert r.model == "llama3.1:8b"


async def test_health_check_true():
    def handler(request):
        return httpx.Response(200, json={"models": []})

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    oc = OllamaClient("http://x", "m", client=client)
    assert await oc.health_check() is True


async def test_health_check_false_on_error():
    def handler(request):
        return httpx.Response(500)

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    oc = OllamaClient("http://x", "m", client=client)
    assert await oc.health_check() is False
