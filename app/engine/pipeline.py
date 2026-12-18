
from app.engine.redactor import RedactionResult, redact_text
from app.rules.base import Detection
from app.rules.email_rule import detect_emails
from app.rules.phone_rule import detect_phone_numbers
from app.rules.network_rule import detect_ip_addresses
from app.rules.secret_rule import detect_secrets


# Higher number means higher priority during overlap resolution.
CATEGORY_PRIORITY = {
    "aws_access_key_id": 4,
    "github_token": 4,
    "credential_assignment": 4,
    "email": 3,
    "phone": 2,
    "ip_address": 1,
}


def resolve_overlaps(detections: list[Detection]) -> list[Detection]:
    """
    Resolve overlapping detections using category priority.

    Higher-priority detections win. For equal priorities,
    longer matches win. The returned list is in text order.
    """
    ranked = sorted(
        detections,
        key=lambda item: (
            -CATEGORY_PRIORITY.get(item.category, 0),
            -(item.end - item.start),
            item.start
        )
    )

    accepted: list[Detection] = []

    for candidate in ranked:
        overlaps = any(
            candidate.start < existing.end
            and existing.start < candidate.end
            for existing in accepted
        )

        if not overlaps:
            accepted.append(candidate)

    return sorted(accepted, key=lambda item: item.start)



def detect_document_text(text: str) -> list[Detection]:
    """
    Detect sensitive information and return resolved
    detections with their original character positions.
    """
    if not isinstance(text, str):
        raise TypeError("Input text must be a string")

    detections = []

    detections.extend(detect_emails(text))
    detections.extend(detect_phone_numbers(text))
    detections.extend(detect_ip_addresses(text))
    detections.extend(detect_secrets(text))

    return resolve_overlaps(detections)


def redact_document_text(text: str) -> RedactionResult:
    """
    Detect and redact sensitive information.
    """
    detections = detect_document_text(text)
    return redact_text(text, detections)
