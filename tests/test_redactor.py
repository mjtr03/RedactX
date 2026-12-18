
import pytest

from app.engine.redactor import redact_text
from app.rules.base import Detection


def test_redact_single_email():
    text = "Contact alice@example.com today."

    detections = [
        Detection("email", 8, 25, "[EMAIL REDACTED]")
    ]

    result = redact_text(text, detections)

    assert result.redacted_text == "Contact [EMAIL REDACTED] today."
    assert result.counts == {"email": 1}
    assert result.total_redactions == 1


def test_redact_multiple_categories():
    text = "alice@example.com called 9876543210"

    detections = [
        Detection("email", 0, 17, "[EMAIL REDACTED]"),
        Detection("phone", 25, 35, "[PHONE REDACTED]")
    ]

    result = redact_text(text, detections)

    assert result.redacted_text == (
        "[EMAIL REDACTED] called [PHONE REDACTED]"
    )
    assert result.counts == {"email": 1, "phone": 1}
    assert result.total_redactions == 2


def test_redact_multiple_spans_from_right_to_left():
    text = "A@example.com B@example.com"

    detections = [
        Detection("email", 0, 13, "[EMAIL REDACTED]"),
        Detection("email", 14, 27, "[EMAIL REDACTED]")
    ]

    result = redact_text(text, detections)

    assert result.redacted_text == (
        "[EMAIL REDACTED] [EMAIL REDACTED]"
    )
    assert result.total_redactions == 2


def test_redact_with_unsorted_detections():
    text = "alice@example.com and 9876543210"

    detections = [
        Detection("phone", 22, 32, "[PHONE REDACTED]"),
        Detection("email", 0, 17, "[EMAIL REDACTED]")
    ]

    result = redact_text(text, detections)

    assert result.redacted_text == (
        "[EMAIL REDACTED] and [PHONE REDACTED]"
    )


def test_empty_detection_list():
    text = "Nothing sensitive here."

    result = redact_text(text, [])

    assert result.redacted_text == text
    assert result.counts == {}
    assert result.total_redactions == 0


def test_reject_overlapping_detections():
    text = "abcdefghij"

    detections = [
        Detection("first", 1, 6, "[FIRST]"),
        Detection("second", 4, 8, "[SECOND]")
    ]

    with pytest.raises(ValueError, match="Overlapping"):
        redact_text(text, detections)


def test_reject_out_of_bounds_detection():
    text = "hello"

    detections = [
        Detection("email", 0, 10, "[EMAIL REDACTED]")
    ]

    with pytest.raises(ValueError, match="beyond"):
        redact_text(text, detections)



def test_reject_negative_position():
    text = "hello"

    # Bypass Detection's constructor validation deliberately
    # to test the redactor's own defensive validation.
    detection = object.__new__(Detection)
    object.__setattr__(detection, "category", "email")
    object.__setattr__(detection, "start", -1)
    object.__setattr__(detection, "end", 3)
    object.__setattr__(detection, "replacement", "[EMAIL REDACTED]")

    with pytest.raises(ValueError, match="negative"):
        redact_text(text, [detection])



def test_reject_invalid_detection_type():
    with pytest.raises(TypeError):
        redact_text("hello", ["not a detection"])


def test_reject_non_string_input():
    with pytest.raises(TypeError):
        redact_text(123, [])
