# Lab 18 - Unit tests for pure helper functions
def calculate_discount(customer_type, order_total):
    """Same logic as Lab 4, so we can test it in isolation."""
    if customer_type == "vip":
        return 0.20
    elif customer_type == "premium":
        return 0.15 if order_total >= 200 else 0.10
    else:
        return 0.05 if order_total >= 100 else 0.00


def chunk_text(full_text):
    """Same chunking logic as the RAG pipeline."""
    return [c.strip() for c in full_text.split("\n\n") if c.strip()]


def check_keywords(answer, keywords):
    """Same keyword check as the eval script."""
    answer_lower = answer.lower()
    return [kw for kw in keywords if kw.lower() not in answer_lower]


# ============================================================
# TESTS
# ============================================================

def test_vip_discount():
    assert calculate_discount("vip", 100) == 0.20
    assert calculate_discount("vip", 5000) == 0.20


def test_premium_discount_high_value():
    assert calculate_discount("premium", 200) == 0.15
    assert calculate_discount("premium", 500) == 0.15


def test_premium_discount_low_value():
    assert calculate_discount("premium", 100) == 0.10
    assert calculate_discount("premium", 199) == 0.10


def test_regular_discount_high_value():
    assert calculate_discount("regular", 100) == 0.05
    assert calculate_discount("regular", 500) == 0.05


def test_regular_discount_low_value():
    assert calculate_discount("regular", 50) == 0.00


def test_chunk_text():
    text = "Section A\n\nSection B\n\n\n\nSection C"
    chunks = chunk_text(text)
    assert len(chunks) == 3
    assert chunks[0] == "Section A"
    assert chunks[1] == "Section B"
    assert chunks[2] == "Section C"


def test_check_keywords_pass():
    answer = "Refunds are accepted within 30 days."
    missing = check_keywords(answer, ["30", "days"])
    assert missing == []


def test_check_keywords_fail():
    answer = "Refunds are accepted within a month."
    missing = check_keywords(answer, ["30", "days"])
    assert "30" in missing
    assert "days" in missing


def test_check_keywords_case_insensitive():
    answer = "Refunds are accepted within 30 Days."
    missing = check_keywords(answer, ["30", "days"])
    assert missing == []