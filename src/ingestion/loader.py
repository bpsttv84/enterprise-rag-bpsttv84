"""Document loaders. # Lesson 2 — Document loading pipeline"""
from pathlib import Path

import structlog

log = structlog.get_logger()


def load_txt(path: Path) -> str:
    """Прочитать .txt в utf-8. Ошибка чтения → лог + пустая строка."""
    try:
        return Path(path).read_text(encoding="utf-8")
    except Exception as exc:  # noqa: BLE001 — любой сбой чтения трактуем как «пропустить»
        log.warning("load_failed", path=str(path), error=str(exc))
        return ""
