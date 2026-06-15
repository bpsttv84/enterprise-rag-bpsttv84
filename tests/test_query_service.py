from src.evaluation.deterministic import DeterministicEvaluator
from src.llm.types import LLMResponse
from src.query_service import QueryService
from src.search.retriever import RetrievedChunk


class FakeRetriever:
    def retrieve(self, query, department=None):
        return [RetrievedChunk("c1", "Україна — текст контексту", 0.9)]


class FakeRouter:
    async def generate(self, query, context, department="general"):
        return LLMResponse(text="Коректна українська відповідь", model="llama3.1:8b"), "simple"


class FakeTracer:
    def __init__(self):
        self.calls = []

    def trace_query(self, **kw):
        self.calls.append(kw)


async def test_answer_full_flow():
    svc = QueryService(FakeRetriever(), FakeRouter(), DeterministicEvaluator())
    ans = await svc.answer("питання?", "hr")
    assert ans.answer == "Коректна українська відповідь"
    assert ans.model_used == "llama3.1:8b"
    assert ans.complexity == "simple"
    assert ans.sources[0]["chunk_id"] == "c1"
    assert ans.deterministic_passed is True
    assert ans.latency_ms >= 0


async def test_answer_calls_tracer_when_present():
    tracer = FakeTracer()
    svc = QueryService(FakeRetriever(), FakeRouter(), DeterministicEvaluator(), tracer=tracer)
    await svc.answer("питання?", "hr")
    assert len(tracer.calls) == 1
    assert tracer.calls[0]["department"] == "hr"
    assert tracer.calls[0]["model"] == "llama3.1:8b"
