"""Chunking strategies. # Lesson 3 — Chunking strategies"""
from enum import Enum
from typing import Callable

from langchain_text_splitters import RecursiveCharacterTextSplitter


class ChunkStrategy(Enum):
    FIXED = "fixed"
    RECURSIVE = "recursive"
    SEMANTIC = "semantic"


class DocumentChunker:
    def __init__(
        self,
        chunk_size: int = 512,
        overlap: int = 64,
        length_function: Callable[[str], int] = len,
    ) -> None:
        self.chunk_size = chunk_size
        self.overlap = overlap
        self.length_function = length_function

    def chunk(self, text: str, strategy: ChunkStrategy) -> list[str]:
        if not text:
            return []
        if strategy == ChunkStrategy.FIXED:
            return self._fixed(text)
        if strategy == ChunkStrategy.RECURSIVE:
            return self._recursive(text)
        if strategy == ChunkStrategy.SEMANTIC:
            return self._semantic(text)
        raise ValueError(f"Unknown chunk strategy: {strategy!r}")

    def _fixed(self, text: str) -> list[str]:
        # Скользящее окно по символам (единица по умолчанию)
        step = max(1, self.chunk_size - self.overlap)
        chunks: list[str] = []
        start = 0
        n = len(text)
        while start < n:
            chunks.append(text[start : start + self.chunk_size])
            start += step
        return chunks

    def _recursive(self, text: str) -> list[str]:
        splitter = RecursiveCharacterTextSplitter(
            chunk_size=self.chunk_size,
            chunk_overlap=self.overlap,
            length_function=self.length_function,
        )
        return splitter.split_text(text)

    def _semantic(self, text: str) -> list[str]:
        paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
        chunks: list[str] = []
        current = ""
        for para in paragraphs:
            if not current:
                current = para
                continue
            merged = f"{current}\n{para}"
            if self.length_function(merged) <= self.chunk_size:
                current = merged
            else:
                chunks.append(current)
                current = para
        if current:
            chunks.append(current)
        return chunks
