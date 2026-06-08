import pytest

from src.preprocessing.deduplicator import Deduplicator


@pytest.fixture
def dedup():
    return Deduplicator()


def test_exact_hash_ignores_case_and_whitespace(dedup):
    assert dedup.exact_hash("Hello   World") == dedup.exact_hash("hello world")


def test_exact_hash_differs_for_different_text(dedup):
    assert dedup.exact_hash("foo") != dedup.exact_hash("bar")


def test_is_duplicate(dedup):
    seen = {dedup.exact_hash("Договір №1")}
    assert dedup.is_duplicate("договір №1", seen) is True
    assert dedup.is_duplicate("Договір №2", seen) is False


def test_fuzzy_near_duplicate_above_threshold(dedup):
    a = "Цей документ описує політику компанії щодо відпусток."
    b = "Цей документ описує політику компанії щодо відпусток!"
    assert dedup.fuzzy_similarity(a, b) >= dedup.FUZZY_THRESHOLD


def test_fuzzy_different_below_threshold(dedup):
    assert dedup.fuzzy_similarity("кіт сидить на даху", "квартальний фінансовий звіт") < dedup.FUZZY_THRESHOLD


def test_fuzzy_empty_pair(dedup):
    assert dedup.fuzzy_similarity("", "") == 1.0
    assert dedup.fuzzy_similarity("щось", "") == 0.0
