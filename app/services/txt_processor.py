
import time
import uuid

from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from app.engine.pipeline import redact_document_text


MAX_TEXT_FILE_SIZE = 5 * 1024 * 1024  # 5 MB


@dataclass(frozen=True)
class TextFileReport:
    original_filename: str
    output_filename: str
    original_size: int
    output_size: int
    redaction_counts: dict[str, int]
    total_redactions: int
    processing_time_ms: float
    processed_at: str


def process_txt_file(
    filename: str,
    file_content: bytes,
    output_dir: Path
) -> TextFileReport:
    """
    Validate, redact and save a TXT document.

    Sensitive values are never included in the report.
    """

    if not isinstance(filename, str) or not filename.strip():
        raise ValueError("Filename must be a non-empty string")

    if Path(filename).suffix.lower() != ".txt":
        raise ValueError("Only TXT files are supported")

    if not isinstance(file_content, bytes):
        raise TypeError("File content must be bytes")

    if len(file_content) > MAX_TEXT_FILE_SIZE:
        raise ValueError("File exceeds the 5 MB size limit")

    if not isinstance(output_dir, Path):
        raise TypeError("Output directory must be a Path")

    start_time = time.perf_counter()

    try:
        original_text = file_content.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise ValueError("File must use valid UTF-8 encoding") from None

    result = redact_document_text(original_text)

    output_dir.mkdir(parents=True, exist_ok=True)

    output_filename = f"{uuid.uuid4().hex}_redacted.txt"
    output_path = output_dir / output_filename

    redacted_bytes = result.redacted_text.encode("utf-8")
    output_path.write_bytes(redacted_bytes)

    processing_time_ms = (
        time.perf_counter() - start_time
    ) * 1000

    return TextFileReport(
        original_filename=Path(filename).name,
        output_filename=output_filename,
        original_size=len(file_content),
        output_size=len(redacted_bytes),
        redaction_counts=result.counts,
        total_redactions=result.total_redactions,
        processing_time_ms=round(processing_time_ms, 3),
        processed_at=datetime.now(timezone.utc).isoformat()
    )
