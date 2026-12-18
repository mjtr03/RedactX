
import pytest

from app.rules.base import Detection


def test_create_valid_detection():
    detection = Detection(
        category="email",
        start=10,
        end=30,
        replacement="[EMAIL REDACTED]"
    )

    assert detection.category == "email"
    assert detection.start == 10
    assert detection.end == 30
    assert detection.replacement == "[EMAIL REDACTED]"


def test_reject_empty_category():
    with pytest.raises(ValueError):
        Detection("", 0, 10, "[REDACTED]")


def test_reject_negative_start():
    with pytest.raises(ValueError):
        Detection("email", -1, 10, "[EMAIL REDACTED]")


def test_reject_invalid_span():
    with pytest.raises(ValueError):
        Detection("email", 10, 10, "[EMAIL REDACTED]")


def test_reject_empty_replacement():
    with pytest.raises(ValueError):
        Detection("email", 0, 10, "")
