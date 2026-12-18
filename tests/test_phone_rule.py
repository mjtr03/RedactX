
import pytest

from app.rules.phone_rule import detect_phone_numbers


def test_detect_standard_indian_mobile():
    text = "Call 9876543210"

    results = detect_phone_numbers(text)

    assert len(results) == 1
    assert text[results[0].start:results[0].end] == "9876543210"
    assert results[0].category == "phone"
    assert results[0].replacement == "[PHONE REDACTED]"


def test_detect_indian_mobile_with_country_code():
    text = "Call +91 9876543210"

    results = detect_phone_numbers(text)

    assert len(results) == 1
    assert text[results[0].start:results[0].end] == "+91 9876543210"


def test_detect_hyphenated_number():
    text = "Call 98765-43210"

    results = detect_phone_numbers(text)

    assert len(results) == 1


def test_detect_multiple_numbers():
    text = "9876543210 and 8765432109"

    results = detect_phone_numbers(text)

    assert len(results) == 2


def test_reject_invalid_start_digit():
    assert detect_phone_numbers("1234567890") == []


def test_reject_long_digit_sequence():
    assert detect_phone_numbers("9876543210123") == []


def test_empty_string():
    assert detect_phone_numbers("") == []


def test_non_string_input():
    with pytest.raises(TypeError):
        detect_phone_numbers(123)
