from src.evaluation.golden import (
    GoldenCase,
    fact_coverage,
    load_golden_set,
    retrieval_hit,
)


def test_load_golden_set_from_repo():
    cases = load_golden_set("data/golden_set.json")
    assert len(cases) >= 10
    assert all(isinstance(c, GoldenCase) for c in cases)
    assert all(c.question and c.department for c in cases)


def test_fact_coverage_full_and_partial():
    assert fact_coverage("Відпустка 24 календарних дні", ["24"]) == 1.0
    assert fact_coverage("оформлюється наказом керівника", ["наказ", "10"]) == 0.5
    assert fact_coverage("будь-що", []) == 1.0  # немає фактів → не штрафуємо


def test_fact_coverage_digit_word_boundary():
    # '5' не повинно співпадати з '15' чи '2025'
    assert fact_coverage("звіт подається через 15 днів", ["5"]) == 0.0
    assert fact_coverage("протягом 5 робочих днів", ["5"]) == 1.0


def test_retrieval_hit():
    sources = [
        {"source_file": "docs/samples_hr/hr_vidpustka.txt", "score": 0.9},
        {"source_file": "docs/samples_hr/hr_vidryadzhennia.txt", "score": 0.1},
    ]
    assert retrieval_hit(sources, "hr_vidpustka") is True
    assert retrieval_hit(sources, "legal_nda") is False
    assert retrieval_hit(sources, "") is True  # без очікуваного джерела — не штрафуємо
