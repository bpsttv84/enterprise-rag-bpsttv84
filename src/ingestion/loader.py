"""Document loaders. # Lesson 2 — Document loading pipeline"""
from pathlib import Path

import pdfplumber
import structlog
from docx import Document

log = structlog.get_logger()


def load_txt(path: str | Path) -> str:
    """Прочитать .txt в utf-8. Ошибка чтения → лог + пустая строка."""
    try:
        return Path(path).read_text(encoding="utf-8")
    except Exception as exc:  # noqa: BLE001 — любой сбой чтения трактуем как «пропустить»
        log.warning("load_failed", path=str(path), error=str(exc))
        return ""


def load_docx(path: str | Path) -> str:
    """Прочитать .docx: абзацы через '\n'. Повреждённый файл → лог + пустая строка."""
    try:
        doc = Document(str(path))
        return "\n".join(p.text for p in doc.paragraphs)
    except Exception as exc:  # noqa: BLE001
        log.warning("load_failed", path=str(path), error=str(exc))
        return ""


def load_pdf(path: str | Path) -> str:
    """Прочитать .pdf: текст страниц через '\n'. Повреждённый файл → лог + пустая строка."""
    try:
        pages: list[str] = []
        with pdfplumber.open(path) as pdf:
            for page in pdf.pages:
                pages.append(page.extract_text() or "")
        return "\n".join(pages)
    except Exception as exc:  # noqa: BLE001
        log.warning("load_failed", path=str(path), error=str(exc))
        return ""


_LOADERS = {".txt": load_txt, ".pdf": load_pdf, ".docx": load_docx}


def load_file(path: str | Path) -> str:
    """Диспетчер по расширению. Неизвестное расширение → ValueError."""
    path = Path(path)
    loader = _LOADERS.get(path.suffix.lower())
    if loader is None:
        log.warning("unsupported_extension", path=str(path), suffix=path.suffix)
        raise ValueError(f"Unsupported file type: {path.suffix!r}")
    return loader(path)
