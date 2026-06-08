"""Deduplication. # Lesson 3 — Deduplication: exact + fuzzy"""
import hashlib
import re
from difflib import SequenceMatcher
from typing import Protocol


def _normalize(text: str) -> str:
    return re.sub(r"\s+", " ", text.strip().lower())


class SimilarityStrategy(Protocol):
    """Шов: способ оценки похожести. Будущий MinHash/LSH реализует тот же метод."""

    def similarity(self, a: str, b: str) -> float: ...


class SequenceMatcherStrategy:
    def similarity(self, a: str, b: str) -> float:
        return SequenceMatcher(None, a, b).ratio()


class Deduplicator:
    FUZZY_THRESHOLD: float = 0.85

    def __init__(self, strategy: SimilarityStrategy | None = None) -> None:
        self._strategy = strategy or SequenceMatcherStrategy()

    def exact_hash(self, text: str) -> str:
        return hashlib.sha256(_normalize(text).encode("utf-8")).hexdigest()

    def is_duplicate(self, text: str, seen_hashes: set[str]) -> bool:
        return self.exact_hash(text) in seen_hashes

    def fuzzy_similarity(self, a: str, b: str) -> float:
        if a == "" and b == "":
            return 1.0
        if a == "" or b == "":
            return 0.0
        return self._strategy.similarity(_normalize(a), _normalize(b))
