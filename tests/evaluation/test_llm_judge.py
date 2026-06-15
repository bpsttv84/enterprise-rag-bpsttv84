from src.evaluation.llm_judge import LLMJudge
from src.llm.types import LLMResponse


def judge_with(text):
    async def _gen(prompt, system):
        return LLMResponse(text=text, model="judge")

    return LLMJudge(_gen)


async def test_judge_parses_and_passes():
    j = judge_with(
        '{"scores": {"factual_accuracy": 2, "completeness": 1, "relevance": 2, '
        '"no_hallucination": 2, "quality": 1}, "reasoning": "ок"}'
    )
    res = await j.judge("q", "a", "ctx")
    assert res.total_score == 8
    assert res.passed is True
    assert res.suspicious is False


async def test_judge_flags_perfect_as_suspicious():
    j = judge_with(
        '{"scores": {"factual_accuracy": 2, "completeness": 2, "relevance": 2, '
        '"no_hallucination": 2, "quality": 2}, "reasoning": "ідеально"}'
    )
    res = await j.judge("q", "a", "ctx")
    assert res.total_score == 10
    assert res.suspicious is True


async def test_judge_handles_code_fence():
    j = judge_with('```json\n{"scores": {"quality": 2}, "reasoning": "x"}\n```')
    res = await j.judge("q", "a", "ctx")
    assert res.total_score == 2


async def test_judge_bad_json_returns_error():
    j = judge_with("это не json")
    res = await j.judge("q", "a", "ctx")
    assert res.error is not None
    assert res.passed is False
