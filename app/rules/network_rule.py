
import ipaddress
import re

from app.rules.base import Detection


IPV4_CANDIDATE_PATTERN = re.compile(
    r"(?<![0-9A-Za-z_.])"
    r"(?:\d{1,3}\.){3}\d{1,3}"
    r"(?![0-9A-Za-z_.])"
)

IPV6_CANDIDATE_PATTERN = re.compile(
    r"(?<![0-9A-Za-z_.])"
    r"(?:[0-9A-Fa-f]*:){2,7}[0-9A-Fa-f]*"
    r"(?![0-9A-Za-z_.])"
)


def detect_ip_addresses(text: str) -> list[Detection]:
    """
    Detect valid IPv4 and IPv6 addresses.

    Returns metadata and positions, never the address values.
    """
    if not isinstance(text, str):
        raise TypeError("Input must be a string")

    candidates = []

    for pattern in (IPV4_CANDIDATE_PATTERN, IPV6_CANDIDATE_PATTERN):
        for match in pattern.finditer(text):
            candidate = match.group()

            try:
                ipaddress.ip_address(candidate)
            except ValueError:
                continue

            candidates.append((match.start(), match.end()))

    candidates.sort(key=lambda item: item[0])

    detections = []

    for start, end in candidates:
        detections.append(
            Detection(
                category="ip_address",
                start=start,
                end=end,
                replacement="[IP ADDRESS REDACTED]"
            )
        )

    return detections
