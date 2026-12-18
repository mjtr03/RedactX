
import re

from app.rules.base import Detection


PHONE_PATTERN = re.compile(
    r"(?<!\d)"
    r"(?:\+91[\s-]?)?"
    r"(?:[6-9]\d{4}[\s-]?\d{5}|"
    r"[6-9]\d{9})"
    r"(?!\d)"
)


def detect_phone_numbers(text: str) -> list[Detection]:
    """
    Detect common Indian mobile number formats.

    Returns detection metadata without storing phone numbers.
    """
    if not isinstance(text, str):
        raise TypeError("Input must be a string")

    detections = []

    for match in PHONE_PATTERN.finditer(text):
        detections.append(
            Detection(
                category="phone",
                start=match.start(),
                end=match.end(),
                replacement="[PHONE REDACTED]"
            )
        )

    return detections
