
import csv
import io
import time
import uuid

from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from app.engine.pipeline import redact_document_text
from app.services.txt_processor import MAX_TEXT_FILE_SIZE


@dataclass(frozen=True)
class CSVFileReport:
    original_filename: str
    output_filename: str
    original_size: int
    output_size: int
    redaction_counts: dict[str, int]
    total_redactions: int
    processing_time_ms: float
    processed_at: str


def process_csv_file(
    filename: str,
    file_content: bytes,
    output_dir: Path
) -> CSVFileReport:
    """
    Validate, redact and save a CSV document.

    CSV structure is preserved using Python's csv module.
    Sensitive values are never included in the report.
    """

    if not isinstance(filename, str) or not filename.strip():
        raise ValueError("Filename must be a non-empty string")

    if Path(filename).suffix.lower() != ".csv":
        raise ValueError("Only CSV files are supported")

    if not isinstance(file_content, bytes):
        raise TypeError("File content must be bytes")

    if len(file_content) > MAX_TEXT_FILE_SIZE:
        raise ValueError("File exceeds the 5 MB size limit")

    if not isinstance(output_dir, Path):
        raise TypeError("Output directory must be a Path")

    start_time = time.perf_counter()

    try:
        decoded_content = file_content.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise ValueError("File must use valid UTF-8 encoding") from None

    try:
        reader = csv.reader(
            io.StringIO(decoded_content, newline="")
        )

        rows = list(reader)

    except csv.Error:
        raise ValueError("Invalid CSV structure") from None

    redaction_counts: dict[str, int] = {}
    cleaned_rows = []

    for row in rows:
        cleaned_row = []

        for cell in row:
            result = redact_document_text(cell)

            cleaned_row.append(result.redacted_text)

            for category, count in result.counts.items():
                redaction_counts[category] = (
                    redaction_counts.get(category, 0) + count
                )

        cleaned_rows.append(cleaned_row)

    output_buffer = io.StringIO(newline="")

    writer = csv.writer(
        output_buffer,
        lineterminator="\r\n"
    )

    writer.writerows(cleaned_rows)

    output_content = output_buffer.getvalue().encode("utf-8")

    output_dir.mkdir(parents=True, exist_ok=True)

    output_filename = f"{uuid.uuid4().hex}_redacted.csv"
    output_path = output_dir / output_filename

    output_path.write_bytes(output_content)

    processing_time_ms = (
        time.perf_counter() - start_time
    ) * 1000

    return CSVFileReport(
        original_filename=Path(filename).name,
        output_filename=output_filename,
        original_size=len(file_content),
        output_size=len(output_content),
        redaction_counts=redaction_counts,
        total_redactions=sum(redaction_counts.values()),
        processing_time_ms=round(processing_time_ms, 3),
        processed_at=datetime.now(timezone.utc).isoformat()
    )
