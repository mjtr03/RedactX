
import pytest

from app.engine.pipeline import (
    redact_document_text,
    resolve_overlaps
)
from app.rules.base import Detection


def test_redact_mixed_sensitive_information():
    text = (
        "Email: alice@example.com; "
        "Phone: 9876543210; "
        "Server: 192.168.1.10; "
        "Token: token=abcdefgh12345678"
    )

    result = redact_document_text(text)

    assert "alice@example.com" not in result.redacted_text
    assert "9876543210" not in result.redacted_text
    assert "192.168.1.10" not in result.redacted_text
    assert "abcdefgh12345678" not in result.redacted_text

    assert "[EMAIL REDACTED]" in result.redacted_text
    assert "[PHONE REDACTED]" in result.redacted_text
    assert "[IP ADDRESS REDACTED]" in result.redacted_text
    assert "[SECRET REDACTED]" in result.redacted_text


def test_mixed_detection_counts():
    text = (
        "alice@example.com "
        "9876543210 "
        "192.168.1.10 "
        "password=abcdefgh12345678"
    )

    result = redact_document_text(text)

    assert result.counts == {
        "email": 1,
        "phone": 1,
        "ip_address": 1,
        "credential_assignment": 1
    }
    assert result.total_redactions == 4


def test_secret_wins_over_phone_detection():
    text = "password=9876543210"

    result = redact_document_text(text)

    assert result.redacted_text == "password=[SECRET REDACTED]"
    assert result.counts == {"credential_assignment": 1}


def test_secret_wins_over_ip_detection():
    text = "token=192.168.1.10"

    result = redact_document_text(text)

    assert result.redacted_text == "token=[SECRET REDACTED]"
    assert result.counts == {"credential_assignment": 1}


def test_preserve_non_sensitive_text():
    text = "Hello! This document contains no sensitive information."

    result = redact_document_text(text)

    assert result.redacted_text == text
    assert result.counts == {}
    assert result.total_redactions == 0


def test_resolve_overlaps_by_priority():
    detections = [
        Detection("phone", 0, 10, "[PHONE REDACTED]"),
        Detection("credential_assignment", 0, 10, "[SECRET REDACTED]")
    ]

    results = resolve_overlaps(detections)

    assert len(results) == 1
    assert results[0].category == "credential_assignment"


def test_resolve_overlaps_by_longer_match():
    detections = [
        Detection("unknown", 0, 5, "[SHORT]"),
        Detection("unknown", 0, 8, "[LONG]")
    ]

    results = resolve_overlaps(detections)

    assert len(results) == 1
    assert results[0].replacement == "[LONG]"


def test_reject_non_string_input():
    with pytest.raises(TypeError):
        redact_document_text(123)
