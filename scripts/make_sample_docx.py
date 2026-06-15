"""Генерує демо-документ .docx (для перевірки DOCX-loader'а). Запуск:
    python scripts/make_sample_docx.py
"""
from pathlib import Path

from docx import Document

OUT = Path(__file__).resolve().parent.parent / "docs" / "samples_eng" / "eng_onboarding.docx"

PARAGRAPHS = [
    "Цей документ описує процес онбордингу нового інженера в команді.",
    "У перший день інженер отримує доступи до репозиторію, трекера задач та середовища розробки.",
    "Налаштування локального оточення виконується за інструкцією у внутрішній базі знань.",
    "Ментор закріплюється за новачком на перші два тижні роботи.",
    "З технічних питань звертайтесь до team-lead: lead@company.ua, телефон +380631234567.",
]


def main() -> None:
    OUT.parent.mkdir(parents=True, exist_ok=True)
    doc = Document()
    doc.add_heading("Онбординг інженера", level=1)
    for p in PARAGRAPHS:
        doc.add_paragraph(p)
    doc.save(str(OUT))
    print(f"created: {OUT}")


if __name__ == "__main__":
    main()
