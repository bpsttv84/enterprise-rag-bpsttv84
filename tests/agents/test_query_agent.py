from dataclasses import dataclass, field

import pytest

from src.agents.query_agent import AgentAnswer, QueryAgent, _parse_float, _parse_json_list


@dataclass
class FakeLLMResp:
    text: str
    model: str = "fake-llm"


class FakeLLM:
    """Повертає підготовлені відповіді по черзі; запам'ятовує промпти."""

    def __init__(self, responses: list[str]) -> None:
        self._responses = list(responses)
        self.prompts: list[str] = []

    async def generate(self, prompt: str, system: str = "") -> FakeLLMResp:
        self.prompts.append(prompt)
        return FakeLLMResp(self._responses.pop(0))


@dataclass
class FakeSvcAnswer:
    answer: str
    model_used: str = "llama3.1:8b"
    sources: list = field(default_factory=lambda: [{"chunk_id": "x", "text": "t", "score": 0.9}])


class FakeService:
    def __init__(self) -> None:
        self.queries: list[str] = []

    async def answer(self, query: str, department: str = "general") -> FakeSvcAnswer:
        self.queries.append(query)
        return FakeSvcAnswer(answer=f"відповідь на: {query}")


def test_classify_simple_vs_complex():
    agent = QueryAgent(None, None)
    assert agent._is_complex("Що таке RAG?") is False
    assert agent._is_complex("Порівняй відпустки HR та інженерів") is True  # маркери
    assert agent._is_complex("x" * 90) is True  # довжина


@pytest.mark.asyncio
async def test_simple_query_direct_path():
    svc = FakeService()
    llm = FakeLLM(["0.9"])  # лише self-reflection
    agent = QueryAgent(svc, llm)

    res = await agent.run("Скільки днів відпустки?", "hr")

    assert isinstance(res, AgentAnswer)
    assert res.is_complex is False
    assert res.sub_queries == ["Скільки днів відпустки?"]
    assert svc.queries == ["Скільки днів відпустки?"]  # без декомпозиції
    assert res.reflection_score == 0.9
    assert len(res.sources) == 1


@pytest.mark.asyncio
async def test_complex_query_decomposed_and_synthesized():
    svc = FakeService()
    # послідовність викликів LLM: decompose -> synthesize -> reflect
    llm = FakeLLM(['["Питання A", "Питання B"]', "Об'єднана відповідь", "0.8"])
    agent = QueryAgent(svc, llm)

    res = await agent.run("Порівняй політику відпусток HR та інженерного відділу", "general")

    assert res.is_complex is True
    assert res.sub_queries == ["Питання A", "Питання B"]
    assert svc.queries == ["Питання A", "Питання B"]  # retrieval по кожному підпитанню
    assert res.answer == "Об'єднана відповідь"
    assert res.reflection_score == 0.8
    assert len(res.sources) == 2  # по одному джерелу з кожного підпитання


@pytest.mark.asyncio
async def test_decompose_fallback_to_original_on_bad_json():
    svc = FakeService()
    llm = FakeLLM(["не JSON взагалі", "синтез", "0.5"])
    agent = QueryAgent(svc, llm)
    res = await agent.run("Порівняй A та B детально, дуже детально і докладно щоб було complex", "general")
    # декомпозиція не розпарсилась → fallback на оригінальний запит
    assert res.sub_queries[0] == svc.queries[0]


def test_parse_json_list():
    assert _parse_json_list('текст ["a", "b"] хвіст') == ["a", "b"]
    assert _parse_json_list("без масиву") == []
    assert _parse_json_list('{"k": 1}') == []


def test_parse_float():
    assert _parse_float("Оцінка: 0.85") == 0.85
    assert _parse_float("1.0") == 1.0
    assert _parse_float("немає числа") == 0.0
    assert _parse_float("0.5 балів") == 0.5
