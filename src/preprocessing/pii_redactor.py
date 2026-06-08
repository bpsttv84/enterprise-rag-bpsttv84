"""PII redaction. # Lesson 3 — PII Redaction pattern"""
import re
from typing import Protocol

# (regex, placeholder) — ПОРЯДОК ВАЖЕН: структурные/длинные раньше коротких числовых
_PATTERNS: list[tuple[str, str]] = [
    (r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", "[EMAIL]"),
    (r"\b(?:\d{1,3}\.){3}\d{1,3}\b", "[IP]"),
    (r"\b\d{3}-\d{2}-\d{4}\b", "[SSN]"),
    (r"\bUA\d{27}\b", "[IBAN]"),
    (r"\b\d{4}[ -]?\d{4}[ -]?\d{4}[ -]?\d{4}\b", "[CARD]"),
    (r"\+?380\d{9}\b", "[PHONE]"),
    (r"\b\d{10}\b", "[TAX_ID]"),
    (r"\b[A-ZА-ЯІЇЄҐ]{2}\d{6}\b", "[PASSPORT]"),
]


class PIIDetector(Protocol):
    """Шов: любая реализация знеособлення. Будущий PresidioPIIDetector реализует тот же метод."""

    def redact(self, text: str) -> tuple[str, int]: ...


class RegexPIIDetector:
    """Дефолтная regex-реализация с 8 паттернами."""

    def __init__(self, patterns: list[tuple[str, str]] | None = None) -> None:
        src = patterns if patterns is not None else _PATTERNS
        self._compiled = [(re.compile(p), ph) for p, ph in src]

    def redact(self, text: str) -> tuple[str, int]:
        count = 0
        for rx, placeholder in self._compiled:
            text, n = rx.subn(placeholder, text)
            count += n
        return text, count


class PIIRedactor:
    """Публичный фасад знеособлення."""

    def __init__(self, detector: PIIDetector | None = None) -> None:
        self._detector = detector or RegexPIIDetector()

    def redact(self, text: str) -> tuple[str, int]:
        if not text:
            return "", 0
        return self._detector.redact(text)
