"""LLM-as-a-Judge. # Lesson 6 — structured judge + red-flag (score==10 suspicious)"""
import json
from dataclasses import dataclass, field

import structlog

log = structlog.get_logger()

PASS_THRESHOLD = 7

JUDGE_SYSTEM = (
    "Ти — суворий оцінювач якості відповідей RAG-системи. "
    "Поверни ЛИШЕ JSON без пояснень."
)

JUDGE_TEMPLATE = (
    "Оціни відповідь за 5 критеріями, кожен 0-2 бали:\n"
    "factual_accuracy, completeness, relevance, no_hallucination, quality.\n"
    "Питання: {query}\nКонтекст: {context}\nВідповідь: {answer}\n\n"
    'Формат: {{"scores": {{"factual_accuracy": int, "completeness": int, '
    '"relevance": int, "no_hallucination": int, "quality": int}}, "reasoning": "..."}}'
)


@dataclass
class JudgeResult:
    scores: dict = field(default_factory=dict)
    total_score: int = 0
    reasoning: str = ""
    passed: bool = False
    suspicious: bool = False
    error: str | None = None


def _extract_json(text: str) -> dict:
    t = text.strip()
    if t.startswith("```"):
        t = t.split("```")[1]
        if t.startswith("json"):
            t = t[4:]
    return json.loads(t)


class LLMJudge:
    """judge_generate: async callable (prompt, system) -> LLMResponse (обычно GeminiClient.generate_pro)."""

    def __init__(self, judge_generate) -> None:
        self._judge_generate = judge_generate

    async def judge(self, query: str, answer: str, context: str) -> JudgeResult:
        prompt = JUDGE_TEMPLATE.format(query=query, context=context, answer=answer)
        resp = await self._judge_generate(prompt, JUDGE_SYSTEM)
        try:
            data = _extract_json(resp.text)
            scores = {k: int(v) for k, v in data.get("scores", {}).items()}
            total = sum(scores.values())
            return JudgeResult(
                scores=scores,
                total_score=total,
                reasoning=data.get("reasoning", ""),
                passed=total >= PASS_THRESHOLD,
                suspicious=total == 10,  # red-flag: подозрительно идеально
            )
        except Exception as exc:  # noqa: BLE001 — кривой JSON не должен валить пайплайн
            log.warning("judge_parse_failed", error=str(exc), raw=resp.text[:200])
            return JudgeResult(error=str(exc))
