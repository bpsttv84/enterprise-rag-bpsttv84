"""Agentic RAG: ReAct-натхнений агент. # Lesson 11 — AI Agents, query decomposition, self-reflection

Для складних (multi-hop) запитів: розкладає на підпитання → retrieval по кожному →
синтез → self-reflection (оцінка якості). Для простих — прямий шлях.
Компоненти інжектуються (тестується на фейках):
  - query_service: async answer(query, department) -> об'єкт з .answer/.sources/.model_used
  - llm: async generate(prompt, system="") -> об'єкт з .text/.model
"""
import json
import re
from dataclasses import dataclass, field

import structlog

log = structlog.get_logger()

# маркери multi-hop / аналітичних запитів
_COMPLEX_MARKERS = (
    "порівня", "проаналіз", "обидв", "усі відділ", "across", "compare",
    "різниц", "відмінност", " та ", " і ",
)


@dataclass
class AgentAnswer:
    answer: str
    is_complex: bool
    sub_queries: list[str] = field(default_factory=list)
    reflection_score: float = 0.0
    model_used: str = ""
    sources: list[dict] = field(default_factory=list)


class QueryAgent:
    """ReAct-натхнений агент над RAG-пайплайном."""

    def __init__(
        self, query_service, llm, max_subqueries: int = 3, complexity_min_len: int = 80
    ) -> None:
        self._svc = query_service
        self._llm = llm
        self._max_sub = max_subqueries
        self._min_len = complexity_min_len

    def _is_complex(self, query: str) -> bool:
        if len(query) >= self._min_len:
            return True
        q = query.lower()
        return any(m in q for m in _COMPLEX_MARKERS)

    async def run(self, query: str, department: str = "general") -> AgentAnswer:
        if not self._is_complex(query):
            res = await self._svc.answer(query, department)
            score = await self._self_reflect(query, res.answer)
            log.info("agent_simple", reflection=score)
            return AgentAnswer(
                answer=res.answer,
                is_complex=False,
                sub_queries=[query],
                reflection_score=score,
                model_used=res.model_used,
                sources=res.sources,
            )

        sub_queries = await self._decompose(query)
        sub_results: list[tuple[str, str]] = []
        sources: list[dict] = []
        model_used = ""
        for sq in sub_queries:
            r = await self._svc.answer(sq, department)
            sub_results.append((sq, r.answer))
            sources.extend(r.sources)
            model_used = r.model_used or model_used
        answer = await self._synthesize(query, sub_results)
        score = await self._self_reflect(query, answer)
        log.info("agent_complex", sub_queries=len(sub_queries), reflection=score)
        return AgentAnswer(
            answer=answer,
            is_complex=True,
            sub_queries=sub_queries,
            reflection_score=score,
            model_used=model_used,
            sources=sources,
        )

    async def _decompose(self, query: str) -> list[str]:
        system = "Ти розбиваєш складне питання на простіші незалежні підпитання."
        prompt = (
            f"Розбий питання максимум на {self._max_sub} простих підпитань. "
            f"Поверни ЛИШЕ JSON-масив рядків, без пояснень.\nПитання: {query}"
        )
        resp = await self._llm.generate(prompt, system)
        subs = [s.strip() for s in _parse_json_list(resp.text) if s.strip()][: self._max_sub]
        return subs or [query]

    async def _synthesize(self, query: str, sub_results: list[tuple[str, str]]) -> str:
        ctx = "\n\n".join(f"Підпитання: {q}\nВідповідь: {a}" for q, a in sub_results)
        system = "Ти поєднуєш відповіді на підпитання в єдину зв'язну відповідь українською."
        prompt = f"Початкове питання: {query}\n\nРезультати пошуку:\n{ctx}\n\nДай повну відповідь."
        resp = await self._llm.generate(prompt, system)
        return resp.text

    async def _self_reflect(self, query: str, answer: str) -> float:
        system = "Оціни, наскільки відповідь відповідає питанню. Поверни ЛИШЕ число від 0.0 до 1.0."
        prompt = f"Питання: {query}\nВідповідь: {answer}\nОцінка:"
        resp = await self._llm.generate(prompt, system)
        return _parse_float(resp.text)


def _parse_json_list(text: str) -> list[str]:
    m = re.search(r"\[.*\]", text, re.DOTALL)
    if not m:
        return []
    try:
        data = json.loads(m.group())
    except (json.JSONDecodeError, ValueError):
        return []
    return [str(x) for x in data] if isinstance(data, list) else []


def _parse_float(text: str) -> float:
    m = re.search(r"[01](?:\.\d+)?|\.\d+", text)
    if not m:
        return 0.0
    try:
        return max(0.0, min(1.0, float(m.group())))
    except ValueError:
        return 0.0
