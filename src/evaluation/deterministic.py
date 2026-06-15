"""Deterministic checks (без LLM). # Lesson 6 — combine with LLM-as-a-Judge"""
import re
from dataclasses import dataclass

from src.preprocessing.pii_redactor import PIIRedactor

_CYRILLIC = re.compile(r"[Ѐ-ӿ]")
_LATIN = re.compile(r"[A-Za-z]")


@dataclass
class DeterministicResult:
    pii_leaked: bool
    latency_ok: bool
    language_ok: bool
    format_ok: bool

    @property
    def passed(self) -> bool:
        return (not self.pii_leaked) and self.latency_ok and self.language_ok and self.format_ok


class DeterministicEvaluator:
    def __init__(self, redactor: PIIRedactor | None = None) -> None:
        self._redactor = redactor or PIIRedactor()

    def check_pii_leak(self, response: str) -> bool:
        _, found = self._redactor.redact(response)
        return found > 0

    def check_latency(self, latency_ms: float, threshold_ms: float = 5000) -> bool:
        return latency_ms <= threshold_ms

    def check_language(self, response: str, expected: str = "uk") -> bool:
        cyr = len(_CYRILLIC.findall(response))
        lat = len(_LATIN.findall(response))
        if cyr + lat == 0:
            return True  # нет букв — не штрафуем
        return cyr >= lat if expected == "uk" else lat > cyr

    def check_format(self, response: str) -> bool:
        return bool(response and response.strip())

    def evaluate(self, response: str, latency_ms: float) -> DeterministicResult:
        return DeterministicResult(
            pii_leaked=self.check_pii_leak(response),
            latency_ok=self.check_latency(latency_ms),
            language_ok=self.check_language(response),
            format_ok=self.check_format(response),
        )
