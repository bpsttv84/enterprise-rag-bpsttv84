"""Генерує PowerPoint-презентацію захисту з нотатками доповідача.
Запуск: python scripts/make_presentation.py
Результат: ../presentation.pptx (поруч із presentation.html)
"""
import sys
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt

OUT = Path(__file__).resolve().parent.parent.parent / "presentation.pptx"

BG = RGBColor(0x0B, 0x0D, 0x10)
FG = RGBColor(0xE6, 0xE8, 0xEC)
ACCENT = RGBColor(0x7C, 0xD1, 0xFF)
MUTED = RGBColor(0x9A, 0xA3, 0xAD)

# (title, [bullets], speaker_notes)
SLIDES = [
    (
        "Enterprise RAG — корпоративний асистент бази знань",
        [
            "Проєктна робота · AI Engineering",
            "Мультитенантний RAG із повним production-pipeline",
            "Стек: Gemini embeddings · Qdrant · BGE reranker · Ollama (RTX 3090) · FastAPI · Streamlit",
            "Доповідач: __________",
        ],
        "Вітаю. Тема роботи — корпоративний RAG-асистент: система, що відповідає на питання "
        "співробітників ВИКЛЮЧНО на основі внутрішніх документів компанії, з посиланнями на джерела. "
        "Реалізовано повний production-pipeline і покрито 112 автотестами. Зараз коротко проведу через "
        "архітектуру, виміряні результати та інженерні рішення.",
    ),
    (
        "Проблема та мета",
        [
            "Знання компанії розкидані по PDF/DOCX — пошук повільний, відповіді неточні",
            "Ризик розголошення персональних даних (PII)",
            "Мета: відповіді природною мовою, з джерелами, без галюцинацій",
            "Дані не покидають периметр (локальна LLM на GPU)",
        ],
        "Проблема: корпоративні знання — у десятках документів, знайти потрібне важко. Класичний "
        "повнотекстовий пошук не розуміє сенсу. Мета — асистент, що дає точну відповідь з посиланням "
        "на документ, обезличує персональні дані і працює локально, щоб корпус не йшов у зовнішні сервіси.",
    ),
    (
        "Архітектура: два потоки",
        [
            "Індексація: документ → loader → PII-редакція → дедуп → chunking → embeddings → Qdrant",
            "Запит: embedding → dense+sparse → RRF → BGE reranker → context → LLM → оцінка",
            "Кожен шар — окремий модуль із Protocol-швом (замінний, тестований)",
        ],
        "Система має два потоки. Офлайн — індексація: документ завантажується, обезличуються персональні "
        "дані, відсіюються дублікати, текст ріжеться на чанки, векторизується і кладеться в Qdrant. "
        "Онлайн — запит: він векторизується, виконується гібридний пошук, злиття результатів, "
        "переранжування, складання контексту і генерація відповіді. Кожен шар ізольований через "
        "інтерфейси-шви — це дало 112 юніт-тестів без зовнішніх сервісів.",
    ),
    (
        "Ingestion + Preprocessing (Заняття 2-3)",
        [
            "Завантажувачі PDF / DOCX / TXT (pdfplumber, python-docx)",
            "PII-редакція: 8 regex-патернів → [EMAIL], [PHONE], [CARD], [TAX_ID]…",
            "Дедуплікація: SHA-256 (точні) + fuzzy (поріг 0.85)",
            "Chunking: 3 стратегії (fixed / recursive / semantic)",
        ],
        "Приймання. Підтримуються PDF, DOCX, TXT. Перед індексацією — обов'язковий препроцесинг: "
        "обезличення PII вісьмома патернами (пошта, телефон, картка, РНОКПП, IBAN тощо), дедуплікація "
        "за SHA-256 і нечітким порівнянням, і розбиття на чанки трьома стратегіями. У демо ви бачили: "
        "повторний документ позначається як дубль, а контакти у джерелах замінені на [EMAIL]/[PHONE].",
    ),
    (
        "Embeddings + Vector DB (Заняття 7-8)",
        [
            "Embeddings: Gemini gemini-embedding-001, вектор 3072",
            "Qdrant: HNSW (m=16), payload-індекси, distance=COSINE",
            "Мультитенантність: namespace-ізоляція по відділах (payload-фільтр)",
            "Захист від silent truncation (свідоме обрізання + лог)",
        ],
        "Векторизація — через Gemini embedding-модель, розмір вектора 3072. Зберігаємо у Qdrant з HNSW-"
        "індексом і payload-індексами. Важливо: реалізована мультитенантність — кожен документ має тег "
        "відділу, і пошук фільтрується по ньому, тобто HR не бачить документи Legal. Фільтр працює і в "
        "dense, і в sparse гілці.",
    ),
    (
        "Гібридний пошук (Заняття 7)",
        [
            "Dense (Qdrant) + Sparse (BM25) — семантика + ключові слова",
            "RRF fusion (k=60) — злиття двох ранжувань",
            "BGE cross-encoder reranker: top-50 → top-5",
            "'Lost in the middle': найрелевантніший чанк — першим у контексті",
        ],
        "Пошук гібридний: dense знаходить за сенсом, sparse (BM25) — за точними ключовими словами; їх "
        "результати зливаються алгоритмом RRF. Далі cross-encoder BGE переранжовує топ-50 у топ-5 — він "
        "точніший за косинусну близькість, бо бачить запит і документ разом. Нарешті враховуємо ефект "
        "'lost in the middle' — кладемо найкращий чанк першим.",
    ),
    (
        "Генерація відповіді (Заняття 6)",
        [
            "Локальна LLM: Ollama llama3.1:8b на RTX 3090 (24 ГБ)",
            "Cost-aware роутер: прості → локально, складні → Gemini API",
            "FORCE_LOCAL_LLM: повністю локальний режим (без платного API)",
            "Промпт із інструкцією відповідати лише за контекстом",
        ],
        "Відповідь генерує локальна модель llama3.1:8b на відеокарті RTX 3090 — це безпечно й безкоштовно. "
        "Реалізований cost-aware роутер: прості запити йдуть локально, складні можуть піти в Gemini API. "
        "У демо все працює локально (прапорець FORCE_LOCAL_LLM) — і це навіть перевага: дані не покидають "
        "периметр. Системний промпт суворо вимагає відповідати лише на основі знайденого контексту.",
    ),
    (
        "Agentic RAG: QueryAgent (Заняття 11)",
        [
            "ReAct-натхнений агент над пайплайном",
            "Складний (multi-hop) запит → декомпозиція на підпитання",
            "Retrieval по кожному підпитанню → синтез відповіді",
            "Self-reflection: агент оцінює якість власної відповіді",
        ],
        "Окремо реалізований агентний режим. Для складних багатокрокових питань (наприклад 'порівняй "
        "політику відпусток HR та інженерів') агент розкладає питання на підпитання, шукає відповідь на "
        "кожне окремо, синтезує підсумок і робить self-reflection — оцінює власну відповідь. Це закриває "
        "тему AI-агентів і ReAct-патерну. У UI є перемикач 'Agentic режим'.",
    ),
    (
        "Оцінка якості (Заняття 4, 9) — виміряно",
        [
            "Golden set: 12 еталонних Q&A по корпусу",
            "fact_coverage = 1.00 · retrieval_recall = 1.00",
            "LLM-as-a-Judge = 6.42/10 · deterministic pass = 0.92",
            "Середня латентність ≈ 3.0 с · усе логується в MLflow",
        ],
        "Найважливіше — система виміряна, а не просто 'працює'. Я зібрав golden set із 12 еталонних "
        "питань по корпусу і прогнав їх через оцінку. Результати: покриття фактів 100% і retrieval recall "
        "100% — тобто система завжди знаходить правильний документ і включає очікувані факти. LLM-суддя "
        "(теж локальний, тому суворий) дав 6.42 з 10. Детерміновані перевірки проходять 92%. Усі прогони "
        "видно в MLflow як експерименти.",
    ),
    (
        "LLMOps observability (Заняття 12)",
        [
            "Langfuse: трасування кожного RAG-запиту (вхід, вихід, латентність, модель)",
            "Інтеграція безпечна: no-op без ключів — не ламає пайплайн",
            "Підіймається профілем docker compose --profile obs (Langfuse + Postgres)",
            "MLflow — трекінг експериментів та метрик оцінки",
        ],
        "Для production важлива спостережуваність. Інтегрований Langfuse — він трасує кожен запит: "
        "промпт, відповідь, латентність, модель. Зроблено акуратно: без ключів трасування просто "
        "вимкнене і нічого не ламає. Разом із MLflow це дає повний LLMOps-стек: метрики якості й "
        "трасування звернень.",
    ),
    (
        "API · UI · Контейнеризація (Заняття 10, 13)",
        [
            "FastAPI: /query, /agent, /ingest, /ingest/file, /stats, /health (DI, версіонування)",
            "Streamlit UI: завантаження документів, запити, метрики, джерела",
            "Multi-stage Dockerfile + docker-compose (Qdrant, MLflow, Ollama, API, UI)",
            "Завантаження власних документів прямо з браузера",
        ],
        "Зовнішній шар: FastAPI з версіонованими ендпоінтами і dependency injection, та Streamlit-UI, де "
        "видно стан системи, можна завантажити власні документи й ставити питання з повними метриками і "
        "джерелами. Усе контейнеризовано: multi-stage Dockerfile і docker-compose піднімають увесь стек "
        "однією командою.",
    ),
    (
        "Інженерна якість",
        [
            "112 автотестів, усі зелені (TDD: тест → код → рефакторинг)",
            "Методологія spec → plan → TDD, часті коміти",
            "Чисті інтерфейси через Protocol (компоненти замінні)",
            "Ленива ініціалізація важких залежностей (torch, mlflow…)",
        ],
        "Особливу увагу приділив інженерній якості. 112 юніт-тестів, усі зелені; кожен модуль писався за "
        "TDD. Архітектура на інтерфейсах-швах — компоненти замінні без переписування (наприклад заглушку "
        "приймача чанків замінив реальний Qdrant-sink без змін пайплайну). Важкі залежності "
        "імпортуються ліниво, тому тести швидкі й без зовнішніх сервісів.",
    ),
    (
        "Виміряні результати (підсумок)",
        [
            "112 тестів зелені · корпус: 9 чанків, 18 PII знеособлено, 1 дубль відсіяно",
            "Golden: fact_coverage 1.00 · recall 1.00 · judge 6.42/10 · det 0.92",
            "Латентність запиту ≈ 1.5-3 с (warm, GPU)",
            "Залізо: RTX 3090 24 ГБ · llama3.1:8b (Q4) · 3072-d embeddings",
        ],
        "Підсумок вимірювань на одному слайді. Це реальні числа з прогонів, не теоретичні. Готовий "
        "показати MLflow і живе демо.",
    ),
    (
        "Виклики та рішення (інженерний досвід)",
        [
            "Gemini embedding-модель text-embedding-004 виведено з ладу → перейшов на gemini-embedding-001 (3072d)",
            "Gemini generation: free-tier квота = 0 → повністю локальна генерація на Ollama (RTX 3090)",
            "MLflow latest відмовився від файлового бекенду → перевів на SQLite",
            "BM25 ігнорував namespace → додав фільтр по відділу і в sparse-гілці",
            "UI вводив в оману на великих файлах → чесний персистентний фідбек",
        ],
        "Найцікавіше для інженера — з чим зіткнувся і як вирішив. Перше: Google вивів з ладу embedding-"
        "модель, що була в дизайні, — я перейшов на актуальну gemini-embedding-001 з розмірністю 3072 і "
        "новою колекцією. Друге: безкоштовний план Gemini має нульову квоту на генерацію — тому я зробив "
        "повністю локальну генерацію на Ollama, що навіть краще для приватності. Третє: новий образ "
        "MLflow відмовився від файлового сховища — перевів на SQLite. Четверте: знайшов і виправив витік "
        "namespace у BM25. П'яте: зробив чесний зворотний зв'язок завантаження. Кожна проблема — "
        "діагностована й вирішена, не обійдена.",
    ),
    (
        "Покриття тем курсу",
        [
            "Зан. 2-3 ingestion/preprocessing · 6 LLM-роутинг · 7 embeddings+hybrid · 8 vector DB",
            "Зан. 9 evaluation · 10 API · 11 AI-агенти · 12 LLMOps · 13 контейнери",
            "Production scaling path → K8s (документовано)",
        ],
        "Майже всі теми курсу застосовані на практиці, а не лише згадані: від препроцесингу і embeddings "
        "до агентів, LLMOps і контейнерів. Для тем, що виходять за масштаб демо (Kubernetes), описаний "
        "production scaling path. Деталі — в architecture.md.",
    ),
    (
        "Демо та запуск · Дякую за увагу",
        [
            "docker compose up -d (Qdrant, MLflow, Ollama) → seed_corpus → API + UI",
            "UI: http://localhost:8501 · MLflow: http://localhost:5000",
            "Завантаж власний документ → постав питання → джерела + метрики",
            "Питання?",
        ],
        "Система запускається однією-двома командами, інструкція для перевірки — у REVIEW.md. Зараз можу "
        "показати живе демо: завантаження документа, запит, джерела і метрики, MLflow з результатами "
        "оцінки. Дякую за увагу — готовий відповісти на питання.",
    ),
]


def _set_bg(slide, prs):
    left = top = 0
    shape = slide.shapes.add_shape(1, 0, 0, prs.slide_width, prs.slide_height)
    shape.fill.solid()
    shape.fill.fore_color.rgb = BG
    shape.line.fill.background()
    shape.shadow.inherit = False
    slide.shapes._spTree.remove(shape._element)
    slide.shapes._spTree.insert(2, shape._element)
    return shape


def build() -> None:
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    for idx, (title, bullets, notes) in enumerate(SLIDES):
        slide = prs.slides.add_slide(blank)
        _set_bg(slide, prs)

        # title
        tb = slide.shapes.add_textbox(Inches(0.6), Inches(0.4), Inches(12.1), Inches(1.1))
        tf = tb.text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]
        run = p.add_run()
        run.text = title
        run.font.size = Pt(32 if idx == 0 else 28)
        run.font.bold = True
        run.font.color.rgb = ACCENT if idx == 0 else FG

        # bullets
        body = slide.shapes.add_textbox(Inches(0.8), Inches(1.8), Inches(11.7), Inches(5.0))
        bf = body.text_frame
        bf.word_wrap = True
        for i, b in enumerate(bullets):
            para = bf.paragraphs[0] if i == 0 else bf.add_paragraph()
            r = para.add_run()
            r.text = ("•  " + b) if idx != 0 else b
            r.font.size = Pt(20 if idx == 0 else 18)
            r.font.color.rgb = FG if idx != 0 else MUTED
            para.space_after = Pt(10)

        # footer
        ft = slide.shapes.add_textbox(Inches(0.6), Inches(7.0), Inches(12), Inches(0.4))
        fr = ft.text_frame.paragraphs[0].add_run()
        fr.text = f"Enterprise RAG · AI Engineering · слайд {idx + 1}/{len(SLIDES)}"
        fr.font.size = Pt(10)
        fr.font.color.rgb = MUTED

        # speaker notes
        slide.notes_slide.notes_text_frame.text = notes

    prs.save(str(OUT))
    print(f"Збережено: {OUT}  ({len(SLIDES)} слайдів з нотатками доповідача)")


if __name__ == "__main__":
    sys.exit(build())
