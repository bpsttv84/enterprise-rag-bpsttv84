"""Фикстуры-фабрики для генерации тестовых документов."""
import pytest
from docx import Document
from fpdf import FPDF


@pytest.fixture
def make_docx(tmp_path):
    """Создаёт .docx из списка абзацев, возвращает путь."""

    def _make(name: str, paragraphs: list[str]):
        path = tmp_path / name
        doc = Document()
        for para in paragraphs:
            doc.add_paragraph(para)
        doc.save(str(path))
        return path

    return _make


@pytest.fixture
def make_pdf(tmp_path):
    """Создаёт одностраничный .pdf с текстом, возвращает путь."""

    def _make(name: str, text: str):
        path = tmp_path / name
        pdf = FPDF()
        pdf.add_page()
        pdf.set_font("helvetica", size=12)
        pdf.multi_cell(0, 10, text)  # позиционный аргумент — стабилен между версиями fpdf2
        pdf.output(str(path))
        return path

    return _make
