from collections import Counter
import time
import uuid

from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

import pymupdf

from collections import Counter

from app.engine.pipeline import detect_document_text
from app.services.txt_processor import MAX_TEXT_FILE_SIZE


@dataclass(frozen=True)
class PDFFileReport:
    original_filename: str
    output_filename: str
    original_size: int
    output_size: int
    redaction_counts: dict[str, int]
    total_redactions: int
    processing_time_ms: float
    processed_at: str


def validate_pdf_input(
    filename: str,
    file_content: bytes,
    output_dir: Path
) -> None:
    """Validate basic PDF processing inputs."""

    if not isinstance(filename, str) or not filename.strip():
        raise ValueError("Filename must be a non-empty string")

    if Path(filename).suffix.lower() != ".pdf":
        raise ValueError("Only PDF files are supported")

    if not isinstance(file_content, bytes):
        raise TypeError("File content must be bytes")

    if len(file_content) > MAX_TEXT_FILE_SIZE:
        raise ValueError("File exceeds the 5 MB size limit")

    if not isinstance(output_dir, Path):
        raise TypeError("Output directory must be a Path")

    if not file_content.startswith(b"%PDF-"):
        raise ValueError("Invalid PDF file signature")


def inspect_pdf_structure(document: pymupdf.Document) -> dict:
    """
    Inspect potentially sensitive or unsupported PDF features.

    Returns counts and presence indicators only.
    Never returns actual metadata values or embedded file contents.
    """
    annotation_count = 0
    widget_count = 0
    image_count = 0
    drawing_count = 0
    link_count = 0

    for page in document:
        annotation_count += len(list(page.annots() or []))
        widget_count += len(list(page.widgets() or []))
        image_count += len(page.get_images(full=True))
        drawing_count += len(page.get_drawings())
        link_count += len(page.get_links())

    metadata = document.metadata or {}

    metadata_fields = [
        key
        for key, value in metadata.items()
        if value is not None and str(value).strip()
    ]

    xml_metadata = document.get_xml_metadata() or ""

    return {
        "page_count": document.page_count,
        "image_count": image_count,
        "annotation_count": annotation_count,
        "widget_count": widget_count,
        "drawing_count": drawing_count,
        "link_count": link_count,
        "embedded_file_count": document.embfile_count(),
        "has_toc": bool(document.get_toc()),
        "metadata_fields": metadata_fields,
        "has_xmp_metadata": bool(xml_metadata.strip()),
    }



def validate_pdf_structure(structure: dict) -> None:
    """
    Reject PDFs containing features our current processor
    cannot safely handle.
    """

    if not isinstance(structure, dict):
        raise TypeError("PDF structure report must be a dictionary")

    required_fields = {
        "page_count",
        "image_count",
        "annotation_count",
        "widget_count",
        "drawing_count",
        "link_count",
        "embedded_file_count",
        "has_toc",
        "metadata_fields",
        "has_xmp_metadata",
    }

    if not required_fields.issubset(structure):
        raise ValueError("Incomplete PDF structure report")

    page_count = structure["page_count"]

    if (
        isinstance(page_count, bool)
        or not isinstance(page_count, int)
        or page_count <= 0
    ):
        raise ValueError("PDF must contain at least one valid page")

    unsupported_features = {
        "image_count": "images",
        "annotation_count": "annotations",
        "widget_count": "form widgets",
        "drawing_count": "drawings",
        "link_count": "links",
        "embedded_file_count": "embedded files",
    }

    for field, description in unsupported_features.items():
        count = structure[field]

        if (
            isinstance(count, bool)
            or not isinstance(count, int)
            or count < 0
        ):
            raise ValueError("Invalid PDF structure report")

        if count > 0:
            raise ValueError(
                f"PDF contains unsupported features: {description}"
            )

    if structure["has_toc"]:
        raise ValueError("PDF bookmarks are not currently supported")

    metadata_fields = structure["metadata_fields"]

    if (
        not isinstance(metadata_fields, list)
        or any(not isinstance(field, str) for field in metadata_fields)
    ):
        raise ValueError("Invalid PDF metadata report")

    # The format field is informational, not identifying.
    identifying_fields = [
        field for field in metadata_fields
        if field.lower() != "format"
    ]

    if identifying_fields:
        raise ValueError(
            "PDF contains metadata that is not currently supported"
        )

    if not isinstance(structure["has_xmp_metadata"], bool):
        raise ValueError("Invalid PDF XMP metadata report")

    if structure["has_xmp_metadata"]:
        raise ValueError("PDF contains unsupported XMP metadata")




def extract_pdf_pages(document: pymupdf.Document) -> list[str]:
    """
    Extract text from every PDF page.

    Returns one string per page, preserving page boundaries.
    """

    page_texts = []

    for page in document:
        page_text = page.get_text("text", sort=True)
        page_texts.append(page_text)

    return page_texts


def extract_page_words(page: pymupdf.Page) -> list[tuple]:
    """
    Extract words and their bounding boxes from a PDF page.
    """

    words = page.get_text("words", sort=True)

    return words


def find_detection_rectangles(
    page: pymupdf.Page,
    page_text: str,
    detection_start: int,
    detection_end: int
) -> list[pymupdf.Rect]:
    """
    Map a character span in extracted page text to PDF word rectangles.

    Returns rectangles only when the complete detection can be mapped.
    """

    words = page.get_text("words", sort=True)

    # Find the character positions of every extracted word.
    cursor = 0
    word_spans = []

    for word in words:
        word_text = word[4]

        start = page_text.find(word_text, cursor)

        if start == -1:
            raise ValueError("Could not reliably map PDF text to coordinates")

        end = start + len(word_text)

        word_spans.append((start, end, word))

        cursor = end

    matching_words = []

    for start, end, word in word_spans:
        if start < detection_end and end > detection_start:
            matching_words.append(word)

    if not matching_words:
        raise ValueError("Could not locate detected text on PDF page")

    # Ensure the detection does not extend into unmapped characters.
    covered_positions = set()

    for start, end, word in word_spans:
        overlap_start = max(start, detection_start)
        overlap_end = min(end, detection_end)

        if overlap_start < overlap_end:
            covered_positions.update(range(overlap_start, overlap_end))

    expected_positions = set(range(detection_start, detection_end))

    if covered_positions != expected_positions:
        raise ValueError("Could not map every detected character to PDF words")

    rectangles = [
        pymupdf.Rect(word[:4])
        for word in matching_words
    ]

    return rectangles



def extract_page_characters(page: pymupdf.Page) -> list[dict]:
    """
    Extract individual characters and their bounding boxes.

    Reconstructs line separators without adding an unnecessary
    trailing newline.
    """
    raw_data = page.get_text("rawdict", sort=True)
    lines = []

    for block in raw_data["blocks"]:
        if "lines" not in block:
            continue

        for line in block["lines"]:
            line_characters = []

            for span in line["spans"]:
                for character in span["chars"]:
                    if character.get("synthetic", False):
                        raise ValueError(
                            "Synthetic PDF characters cannot be safely mapped"
                        )

                    line_characters.append({
                        "character": character["c"],
                        "rect": pymupdf.Rect(character["bbox"])
                    })

            lines.append(line_characters)

    characters = []

    for index, line_characters in enumerate(lines):
        if index > 0:
            characters.append({
                "character": "\n",
                "rect": None
            })

        characters.extend(line_characters)

    return characters



def find_character_rectangles(
    page: pymupdf.Page,
    page_text: str,
    detection_start: int,
    detection_end: int
) -> list[pymupdf.Rect]:
    """
    Map a detected character span to character-level PDF rectangles.

    Rejects mappings when extracted characters do not exactly match
    the requested page-text span.
    """

    if not isinstance(page_text, str):
        raise TypeError("Page text must be a string")

    if (
        not isinstance(detection_start, int)
        or isinstance(detection_start, bool)
        or not isinstance(detection_end, int)
        or isinstance(detection_end, bool)
    ):
        raise ValueError("Detection positions must be integers")

    if (
        detection_start < 0
        or detection_end <= detection_start
        or detection_end > len(page_text)
    ):
        raise ValueError("Invalid detection positions")

    characters = extract_page_characters(page)

    extracted_text = "".join(
        item["character"] for item in characters
    )

    if extracted_text != page_text:
        raise ValueError(
            "PDF character sequence does not match extracted page text"
        )

    selected = characters[detection_start:detection_end]

    if len(selected) != detection_end - detection_start:
        raise ValueError("Incomplete character mapping")

    if any(item["character"].isspace() for item in selected):
        raise ValueError(
            "Whitespace-containing detections need special handling"
        )

    rectangles = [item["rect"] for item in selected]

    if any(rect.is_empty or not rect.is_valid for rect in rectangles):
        raise ValueError("Invalid character bounding box")

    return rectangles


def apply_page_redactions(
    page: pymupdf.Page,
    rectangles: list[pymupdf.Rect]
) -> int:
    """
    Apply actual PDF redactions to the supplied character rectangles.

    Returns the number of redaction annotations applied.
    """

    if not rectangles:
        return 0

    for rectangle in rectangles:
        if not isinstance(rectangle, pymupdf.Rect):
            raise TypeError("Every rectangle must be a PyMuPDF Rect")

        if rectangle.is_empty or not rectangle.is_valid:
            raise ValueError("Invalid redaction rectangle")

        if not page.rect.contains(rectangle):
            raise ValueError("Redaction rectangle lies outside the page")

    # Add annotations before applying them.
    for rectangle in rectangles:
        page.add_redact_annot(
            rectangle,
            fill=(0, 0, 0),
            cross_out=False
        )

    # Explicitly remove overlapping text.
    page.apply_redactions(
        images=0,
        graphics=0,
        text=0
    )

    return len(rectangles)



def process_pdf_file(
    filename: str,
    file_content: bytes,
    output_dir: Path
) -> PDFFileReport:

    validate_pdf_input(filename, file_content, output_dir)

    start_time = time.perf_counter()

    output_filename = f"{uuid.uuid4().hex}_redacted.pdf"
    output_path = output_dir / output_filename

    redaction_counts = Counter()

    try:
        with pymupdf.open(
            stream=file_content,
            filetype="pdf"
        ) as document:

            if document.needs_pass:
                raise ValueError(
                    "Password-protected PDFs are not supported"
                )

            if document.is_repaired:
                raise ValueError(
                    "Damaged PDFs are not supported"
                )

            structure = inspect_pdf_structure(document)
            validate_pdf_structure(structure)

            for page in document:

                characters = extract_page_characters(page)

                page_text = "".join(
                    item["character"]
                    for item in characters
                )

                if not page_text.strip():
                    raise ValueError(
                        "PDF contains a page without extractable text"
                    )

                detections = detect_document_text(page_text)

                page_rectangles = []

                for detection in detections:

                    selected = characters[
                        detection.start:detection.end
                    ]

                    if len(selected) != detection.end - detection.start:
                        raise ValueError(
                            "Incomplete PDF character mapping"
                        )

                    for item in selected:

                        if item["character"].isspace():
                            continue

                        rectangle = item["rect"]

                        if (
                            rectangle is None
                            or rectangle.is_empty
                            or not rectangle.is_valid
                        ):
                            raise ValueError(
                                "Invalid PDF character coordinates"
                            )

                        page_rectangles.append(rectangle)

                    redaction_counts[detection.category] += 1

                # Apply all redactions together.
                apply_page_redactions(
                    page,
                    page_rectangles
                )

            output_content = document.tobytes(
                garbage=4,
                deflate=True,
                clean=True
            )

        # Reopen and verify the generated document.
        with pymupdf.open(
            stream=output_content,
            filetype="pdf"
        ) as verified_document:

            verification_structure = inspect_pdf_structure(
                verified_document
            )

            # Redaction itself introduces black rectangle drawings.
            verification_structure["drawing_count"] = 0

            validate_pdf_structure(
                verification_structure
            )

            for page in verified_document:

                verified_text = page.get_text(
                    "text",
                    sort=True
                )

                if detect_document_text(verified_text):
                    raise ValueError(
                        "PDF redaction verification failed"
                    )

                verified_characters = extract_page_characters(page)

                reconstructed_text = "".join(
                    item["character"]
                    for item in verified_characters
                )

                if detect_document_text(reconstructed_text):
                    raise ValueError(
                        "PDF character verification failed"
                    )

        # Save only after verification succeeds.
        output_dir.mkdir(
            parents=True,
            exist_ok=True
        )

        output_path.write_bytes(output_content)

        return PDFFileReport(
            original_filename=Path(filename).name,
            output_filename=output_filename,
            original_size=len(file_content),
            output_size=len(output_content),
            redaction_counts=dict(redaction_counts),
            total_redactions=sum(redaction_counts.values()),
            processing_time_ms=round(
                (time.perf_counter() - start_time) * 1000,
                3
            ),
            processed_at=datetime.now(
                timezone.utc
            ).isoformat()
        )

    except Exception:
        output_path.unlink(missing_ok=True)
        raise
