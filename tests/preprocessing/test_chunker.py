import pytest

from src.preprocessing.chunker import DocumentChunker, ChunkStrategy


def test_fixed_overlap():
    chunker = DocumentChunker(chunk_size=100, overlap=20)
    text = "x" * 250
    chunks = chunker.chunk(text, ChunkStrategy.FIXED)
    # шаг = 100 - 20 = 80 → старты 0,80,160,240 → 4 чанка
    assert len(chunks) == 4
    assert chunks[0] == "x" * 100
    # перекрытие: последние 20 симв. чанка 0 == первые 20 симв. чанка 1
    assert chunks[0][-20:] == chunks[1][:20]


def test_recursive_respects_size():
    chunker = DocumentChunker(chunk_size=50, overlap=10)
    text = "Перше речення. " * 30
    chunks = chunker.chunk(text, ChunkStrategy.RECURSIVE)
    assert len(chunks) > 1
    assert all(len(c) <= 60 for c in chunks)  # допуск к границам слов


def test_semantic_merges_small_paragraphs():
    chunker = DocumentChunker(chunk_size=100, overlap=0)
    text = "абзац один.\n\nабзац два.\n\nабзац три."
    chunks = chunker.chunk(text, ChunkStrategy.SEMANTIC)
    # три коротких абзаца сливаются в один чанк (< chunk_size)
    assert len(chunks) == 1
    assert "абзац один." in chunks[0] and "абзац три." in chunks[0]


def test_semantic_oversized_paragraph_stays_whole():
    chunker = DocumentChunker(chunk_size=10, overlap=0)
    big = "це дуже довгий абзац більший за ліміт"
    chunks = chunker.chunk(big, ChunkStrategy.SEMANTIC)
    assert chunks == [big]  # не дробится


def test_empty_returns_empty():
    chunker = DocumentChunker()
    assert chunker.chunk("", ChunkStrategy.FIXED) == []


def test_unknown_strategy_raises():
    chunker = DocumentChunker()
    with pytest.raises(ValueError):
        chunker.chunk("текст", "bogus")


def test_length_function_is_used_in_semantic():
    # длина в СЛОВАХ: лимит 3 слова на чанк
    chunker = DocumentChunker(chunk_size=3, overlap=0, length_function=lambda s: len(s.split()))
    text = "один два\n\nтри чотири\n\nп'ять шість"
    chunks = chunker.chunk(text, ChunkStrategy.SEMANTIC)
    # каждый абзац = 2 слова; два абзаца = 4 слова > 3 → не сливаются
    assert len(chunks) == 3
