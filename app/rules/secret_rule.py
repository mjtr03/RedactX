
import re

from app.rules.base import Detection


AWS_KEY_PATTERN = re.compile(
    r"\b(?:AKIA|ASIA)[A-Z0-9]{16}\b"
)

GITHUB_TOKEN_PATTERN = re.compile(
    r"\bgh[pousr]_[A-Za-z0-9]{20,}\b"
)

ASSIGNMENT_PATTERN = re.compile(
    r"""(?i)\b(?:api[_-]?key|secret|token|password)\b\s*[:=]\s*
    (?P<quote>["']?)
    (?P<value>[A-Za-z0-9._~+/=-]{8,})
    (?P=quote)""",
    re.VERBOSE,
)


PRIVATE_KEY_PATTERN = re.compile(
    r"-----BEGIN (?P<key_type>"
    r"(?:RSA |EC |OPENSSH |ENCRYPTED )?PRIVATE KEY"
    r")-----[ \t]*\r?\n"
    r"[\s\S]*?"
    r"\r?\n-----END (?P=key_type)-----"
)


def detect_secrets(text: str) -> list[Detection]:
    """
    Detect supported secret patterns.

    Returns Detection objects containing positions and categories,
    without storing the actual secret values.
    """
    if not isinstance(text, str):
        raise TypeError("Input must be a string")

    candidates: list[Detection] = []

    for match in AWS_KEY_PATTERN.finditer(text):
        candidates.append(
            Detection(
                category="aws_access_key_id",
                start=match.start(),
                end=match.end(),
                replacement="[SECRET REDACTED]"
            )
        )

    for match in GITHUB_TOKEN_PATTERN.finditer(text):
        candidates.append(
            Detection(
                category="github_token",
                start=match.start(),
                end=match.end(),
                replacement="[SECRET REDACTED]"
            )
        )

    for match in ASSIGNMENT_PATTERN.finditer(text):
        start, end = match.span("value")

        candidates.append(
            Detection(
                category="credential_assignment",
                start=start,
                end=end,
                replacement="[SECRET REDACTED]"
            )
        )

    
    for match in PRIVATE_KEY_PATTERN.finditer(text):
        candidates.append(
            Detection(
                category="private_key_block",
                start=match.start(),
                end=match.end(),
                replacement="[PRIVATE KEY REDACTED]"
            )
        )
    

    # Sort by starting position, preferring longer matches
    # when two detections begin at the same position.
    candidates.sort(
        key=lambda item: (item.start, -(item.end - item.start))
    )

    # Discard overlapping detections to avoid duplicate redactions.
    accepted: list[Detection] = []

    for candidate in candidates:
        if accepted and candidate.start < accepted[-1].end:
            continue

        accepted.append(candidate)

    return accepted
