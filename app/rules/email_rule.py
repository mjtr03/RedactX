
import re

from app.rules.base import Detection


EMAIL_PATTERN = re.compile(
    r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"
)


def detect_emails(text: str) -> list[Detection]:
    """
    Detect email addresses and return their positions,
    category, and replacement without storing their values.
    """
    if not isinstance(text, str):
        raise TypeError("Input must be a string")

    detections = []

    for match in EMAIL_PATTERN.finditer(text):
        detections.append(
            Detection(
                category="email",
                start=match.start(),
                end=match.end(),
                replacement="[EMAIL REDACTED]"
            )
        )

    return detections
