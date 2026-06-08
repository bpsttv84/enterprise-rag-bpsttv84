import pytest

from src.ingestion.loader import load_docx, load_file, load_pdf, load_txt


def test_load_txt_reads_utf8(tmp_path):
    path = tmp_path / "doc.txt"
    path.write_text("Привіт, світ", encoding="utf-8")
    assert load_txt(path) == "Привіт, світ"


def test_load_txt_missing_file_returns_empty(tmp_path):
    assert load_txt(tmp_path / "nope.txt") == ""


def test_load_docx_joins_paragraphs(make_docx):
    path = make_docx("doc.docx", ["Перший абзац", "Другий абзац"])
    text = load_docx(path)
    assert "Перший абзац" in text
    assert "Другий абзац" in text
    assert text == "Перший абзац\nДругий абзац"


def test_load_docx_corrupted_returns_empty(tmp_path):
    path = tmp_path / "broken.docx"
    path.write_bytes(b"not a real docx")
    assert load_docx(path) == ""


def test_load_pdf_extracts_text(make_pdf):
    path = make_pdf("doc.pdf", "HelloRAG keyword")
    text = load_pdf(path)
    assert "HelloRAG" in text.replace(" ", "")


def test_load_pdf_corrupted_returns_empty(tmp_path):
    path = tmp_path / "broken.pdf"
    path.write_bytes(b"%PDF-not-really")
    assert load_pdf(path) == ""


def test_load_file_dispatches_by_extension(tmp_path, make_docx):
    txt = tmp_path / "a.txt"
    txt.write_text("plain text", encoding="utf-8")
    assert load_file(txt) == "plain text"

    docx = make_docx("b.docx", ["docx body"])
    assert "docx body" in load_file(docx)


def test_load_file_is_case_insensitive(tmp_path):
    txt = tmp_path / "UP.TXT"
    txt.write_text("x", encoding="utf-8")
    assert load_file(txt) == "x"


def test_load_file_unknown_extension_raises(tmp_path):
    path = tmp_path / "data.csv"
    path.write_text("a,b", encoding="utf-8")
    with pytest.raises(ValueError):
        load_file(path)


def test_load_file_dispatches_pdf(make_pdf):
    path = make_pdf("c.pdf", "DispatchPDF token")
    assert "DispatchPDF" in load_file(path).replace(" ", "")
