"""Общий тип ответа LLM."""
from dataclasses import dataclass


@dataclass
class LLMResponse:
    text: str
    model: str
    tokens_used: int = 0
    latency_ms: float = 0.0
