from src.ingestion.loader import load_txt


def test_load_txt_reads_utf8(tmp_path):
    path = tmp_path / "doc.txt"
    path.write_text("Привіт, світ", encoding="utf-8")
    assert load_txt(path) == "Привіт, світ"


def test_load_txt_missing_file_returns_empty(tmp_path):
    assert load_txt(tmp_path / "nope.txt") == ""
