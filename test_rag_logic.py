# Lab 18b - Tests for RAG logic that do NOT require API calls
from pathlib import Path


def load_and_chunk(path):
    """Same logic as rag_pipeline.py, without any API calls."""
    with open(path, "r", encoding="utf-8") as f:
        full_text = f.read()
    return [c.strip() for c in full_text.split("\n\n") if c.strip()]


def test_policy_document_loads():
    doc_path = Path(__file__).resolve().parent / "clouddesk_policy.txt"
    assert doc_path.exists(), "Policy document must exist"


def test_policy_has_expected_sections():
    doc_path = Path(__file__).resolve().parent / "clouddesk_policy.txt"
    chunks = load_and_chunk(doc_path)
    assert len(chunks) >= 5

    combined = "\n".join(chunks).lower()
    assert "refund policy" in combined
    assert "login and password" in combined
    assert "data storage" in combined
    assert "subscription plans" in combined
    assert "cancellation" in combined
    assert "support hours" in combined


def test_refund_policy_contains_key_facts():
    doc_path = Path(__file__).resolve().parent / "clouddesk_policy.txt"
    chunks = load_and_chunk(doc_path)
    combined = "\n".join(chunks).lower()

    assert "30 days" in combined
    assert "48" in combined
    assert "5 business days" in combined


def test_login_section_contains_key_facts():
    doc_path = Path(__file__).resolve().parent / "clouddesk_policy.txt"
    chunks = load_and_chunk(doc_path)
    combined = "\n".join(chunks).lower()

    assert "forgot password" in combined
    assert "caps lock" in combined