# Демо-документи

Набір синтетичних документів для відтворюваного демо/перевірки. Дані вигадані.
Демонструють: знеособлення PII, дедуплікацію, ізоляцію за відділами, різні формати.

| Папка | Відділ | Файли | Особливості |
|-------|--------|-------|-------------|
| `samples_hr/` | hr | відпустка, відрядження, **копія відпустки** | PII (email, телефон, РНОКПП); **дублікат** для демо dedup |
| `samples_legal/` | legal | NDA, регламент договорів | PII (IBAN, email) |
| `samples_eng/` | engineering | регламент розгортання (.txt), онбординг (.docx) | PII (IP, телефон, email); формат **.docx** |

> `.docx` генерується скриптом: `python scripts/make_sample_docx.py`

## Індексація (демо мультитенантності)
```bash
python scripts/ingest_sample_docs.py docs/samples_hr    --department hr        --strategy recursive
python scripts/ingest_sample_docs.py docs/samples_legal --department legal     --strategy recursive
python scripts/ingest_sample_docs.py docs/samples_eng   --department engineering --strategy semantic
```

Після індексації перевірити ізоляцію: запит від `hr` не повертає документи `engineering`.
