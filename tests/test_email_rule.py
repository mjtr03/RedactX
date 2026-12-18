
import pytest

from app.rules.email_rule import detect_emails


def test_detect_single_email():
    text = "Contact me at test@example.com"

    results = detect_emails(text)

    assert len(results) == 1
    assert text[results[0].start:results[0].end] == "test@example.com"
    assert results[0].category == "email"
    assert results[0].replacement == "[EMAIL REDACTED]"


def test_detect_multiple_emails():
    text = "test@example.com and admin@example.org"

    results = detect_emails(text)

    assert len(results) == 2


def test_no_email_found():
    assert detect_emails("Hello world") == []


def test_empty_string():
    assert detect_emails("") == []


def test_non_string_input():
    with pytest.raises(TypeError):
        detect_emails(123)
