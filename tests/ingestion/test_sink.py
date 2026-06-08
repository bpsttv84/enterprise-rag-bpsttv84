from src.ingestion.sink import PreprocessingSink
from src.preprocessing.metadata import build_metadata


def test_preprocessing_sink_accumulates_in_order():
    sink = PreprocessingSink()
    m0 = build_metadata("a.txt", "hr", 0, 2, "fixed", 0)
    m1 = build_metadata("a.txt", "hr", 1, 2, "fixed", 0)
    sink.consume("chunk-0", m0)
    sink.consume("chunk-1", m1)
    assert len(sink.items) == 2
    assert sink.items[0][0] == "chunk-0"
    assert sink.items[1][1].chunk_index == 1


def test_preprocessing_sink_starts_empty():
    assert PreprocessingSink().items == []
