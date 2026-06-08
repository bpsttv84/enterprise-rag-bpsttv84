import pytest

from src.preprocessing.pii_redactor import PIIRedactor


@pytest.fixture
def redactor():
    return PIIRedactor()


def test_email(redactor):
    out, n = redactor.redact("пишіть на ivan.petrov@company.ua будь ласка")
    assert "[EMAIL]" in out
    assert "ivan.petrov@company.ua" not in out
    assert n == 1


def test_phone_ua(redactor):
    out, n = redactor.redact("телефон +380991234567")
    assert "[PHONE]" in out and n == 1


def test_ssn(redactor):
    out, n = redactor.redact("SSN 123-45-6789")
    assert "[SSN]" in out and n == 1


def test_credit_card(redactor):
    out, n = redactor.redact("картка 4111 1111 1111 1111")
    assert "[CARD]" in out and n == 1


def test_tax_id_rnokpp(redactor):
    out, n = redactor.redact("РНОКПП 1234567890 у договорі")
    assert "[TAX_ID]" in out and n == 1


def test_passport_ua(redactor):
    out, n = redactor.redact("паспорт АБ123456 виданий")
    assert "[PASSPORT]" in out and n == 1


def test_ip(redactor):
    out, n = redactor.redact("сервер 192.168.0.1 недоступний")
    assert "[IP]" in out and n == 1


def test_iban_ua(redactor):
    out, n = redactor.redact("рахунок UA213223130000026007233566001 активний")
    assert "[IBAN]" in out and n == 1


def test_counts_multiple(redactor):
    out, n = redactor.redact("a@b.ua і c@d.ua")
    assert n == 2 and out.count("[EMAIL]") == 2


def test_clean_text_untouched(redactor):
    text = "Звичайний текст без персональних даних."
    out, n = redactor.redact(text)
    assert out == text and n == 0


def test_empty(redactor):
    assert redactor.redact("") == ("", 0)
