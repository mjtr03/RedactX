
from dataclasses import dataclass

from app.rules.base import Detection


@dataclass(frozen=True)
class RedactionResult:
    """Cleaned text and non-sensitive redaction statistics."""

    redacted_text: str
    counts: dict[str, int]

    @property
    def total_redactions(self) -> int:
        return sum(self.counts.values())


def redact_text(
    text: str,
    detections: list[Detection]
) -> RedactionResult:
    """
    Replace detected sensitive spans in the original text.

    Replacements are applied from right to left so that
    earlier character positions remain valid.
    """
    if not isinstance(text, str):
        raise TypeError("Input text must be a string")

    if not isinstance(detections, list):
        raise TypeError("Detections must be provided as a list")

    validated = []

    for detection in detections:
        if not isinstance(detection, Detection):
            raise TypeError("Every item must be a Detection object")

        if (
            isinstance(detection.start, bool)
            or not isinstance(detection.start, int)
            or isinstance(detection.end, bool)
            or not isinstance(detection.end, int)
        ):
            raise ValueError("Detection positions must be integers")

        if detection.start < 0:
            raise ValueError("Detection start cannot be negative")

        if detection.end <= detection.start:
            raise ValueError("Detection end must be greater than start")

        if detection.end > len(text):
            raise ValueError("Detection extends beyond the input text")

        if not isinstance(detection.category, str) or not detection.category:
            raise ValueError("Detection category must be a non-empty string")

        if not isinstance(detection.replacement, str) or not detection.replacement:
            raise ValueError("Detection replacement must be a non-empty string")

        validated.append(detection)

    # Sort from left to right to check for overlapping spans.
    validated.sort(key=lambda item: (item.start, item.end))

    for previous, current in zip(validated, validated[1:]):
        if current.start < previous.end:
            raise ValueError("Overlapping detections are not allowed")

    # Apply replacements from right to left.
    redacted_text = text
    counts: dict[str, int] = {}

    for detection in reversed(validated):
        redacted_text = (
            redacted_text[:detection.start]
            + detection.replacement
            + redacted_text[detection.end:]
        )

        counts[detection.category] = (
            counts.get(detection.category, 0) + 1
        )

    return RedactionResult(
        redacted_text=redacted_text,
        counts=counts
    )
