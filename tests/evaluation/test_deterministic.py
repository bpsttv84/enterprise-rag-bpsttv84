from src.evaluation.deterministic import DeterministicEvaluator


def ev():
    return DeterministicEvaluator()


def test_pii_leak_detected():
    assert ev().check_pii_leak("пишіть на ivan@b.ua") is True
    assert ev().check_pii_leak("Все гаразд, без даних") is False


def test_latency():
    assert ev().check_latency(100) is True
    assert ev().check_latency(6000) is False


def test_language():
    assert ev().check_language("Це українська відповідь") is True
    assert ev().check_language("This is an english answer text") is False


def test_format():
    assert ev().check_format("") is False
    assert ev().check_format("   ") is False
    assert ev().check_format("відповідь") is True


def test_evaluate_pass_and_fail():
    good = ev().evaluate("Коректна українська відповідь", 200)
    assert good.passed is True

    leaked = ev().evaluate("контакт ivan@b.ua", 200)
    assert leaked.pii_leaked is True
    assert leaked.passed is False
