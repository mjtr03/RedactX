from pathlib import Path
import pytest
import pymupdf
from app.engine.pipeline import redact_document_text
from app.rules.email_rule import detect_emails
from app.services.pdf_processor import inspect_pdf_structure
from app.services.pdf_processor import validate_pdf_structure


from app.services.pdf_processor import (
    validate_pdf_input,
    extract_pdf_pages,
    extract_page_words,
    find_detection_rectangles,
    extract_page_characters,
    find_character_rectangles,
    apply_page_redactions,
)


def create_test_pdf(text: str = "Contact: test@example.com"):
    """Create a small PDF in memory for testing."""
    document = pymupdf.open()
    page = document.new_page()
    page.insert_text((50, 72), text)
    return document


def test_validate_accepts_valid_pdf():
    document = create_test_pdf()
    pdf_bytes = document.tobytes()
    document.close()

    validate_pdf_input(
        "sample.pdf",
        pdf_bytes,
        pytest.Path(".") if hasattr(pytest, "Path") else Path(".")
    )


def test_validate_rejects_wrong_extension():
    with pytest.raises(ValueError, match="Only PDF"):
        validate_pdf_input("sample.txt", b"%PDF-test", Path("."))


def test_validate_rejects_invalid_signature():
    with pytest.raises(ValueError, match="signature"):
        validate_pdf_input("sample.pdf", b"not a PDF", Path("."))


def test_extract_pdf_pages():
    document = create_test_pdf()

    try:
        pages = extract_pdf_pages(document)
        assert len(pages) == 1
        assert "test@example.com" in pages[0]
    finally:
        document.close()


def test_extract_page_words():
    document = create_test_pdf()

    try:
        words = extract_page_words(document[0])
        word_texts = [word[4] for word in words]

        assert "Contact:" in word_texts
        assert "test@example.com" in word_texts
    finally:
        document.close()


def test_find_detection_rectangles():
    document = create_test_pdf()

    try:
        page = document[0]
        page_text = page.get_text("text", sort=True)

        start = page_text.index("test@example.com")
        end = start + len("test@example.com")

        rectangles = find_detection_rectangles(
            page, page_text, start, end
        )

        assert len(rectangles) == 1
        assert rectangles[0].is_valid
        assert not rectangles[0].is_empty
    finally:
        document.close()


def test_find_detection_rectangles_rejects_unmapped_text():
    document = create_test_pdf()

    try:
        page = document[0]

        with pytest.raises(ValueError):
            find_detection_rectangles(
                page, "something completely different", 0, 10
            )
    finally:
        document.close()



from app.services.pdf_processor import (
    extract_page_characters,
    find_character_rectangles,
)


def test_extract_page_characters():
    document = create_test_pdf()

    try:
        characters = extract_page_characters(document[0])

        assert len(characters) > 0
        assert characters[0]["character"] == "C"
        assert isinstance(characters[0]["rect"], pymupdf.Rect)
    finally:
        document.close()


def test_find_character_rectangles():
    document = create_test_pdf()

    try:
        page = document[0]
        page_text = page.get_text("text", sort=True)

        start = page_text.index("test@example.com")
        end = start + len("test@example.com")

        rectangles = find_character_rectangles(
            page, page_text, start, end
        )

        assert len(rectangles) == len("test@example.com")
        assert all(rect.is_valid for rect in rectangles)
    finally:
        document.close()



def test_apply_page_redactions_removes_email():
    document = create_test_pdf()

    try:
        page = document[0]
        page_text = page.get_text("text", sort=True)

        start = page_text.index("test@example.com")
        end = start + len("test@example.com")

        rectangles = find_character_rectangles(
            page, page_text, start, end
        )

        annotation_count = apply_page_redactions(
            page, rectangles
        )

        assert annotation_count == len("test@example.com")

        redacted_text = page.get_text("text", sort=True)

        assert "test@example.com" not in redacted_text
        assert "Contact:" in redacted_text

    finally:
        document.close()



def test_redaction_survives_save_and_reopen(tmp_path):
    document = create_test_pdf(
        "Contact: test@example.com"
    )

    output_path = tmp_path / "redacted.pdf"

    try:
        page = document[0]
        page_text = page.get_text("text", sort=True)

        start = page_text.index("test@example.com")
        end = start + len("test@example.com")

        rectangles = find_character_rectangles(
            page, page_text, start, end
        )

        apply_page_redactions(page, rectangles)

        document.save(
            output_path,
            garbage=4,
            deflate=True
        )
    finally:
        document.close()

    reopened = pymupdf.open(output_path)

    try:
        extracted_text = "\n".join(
            page.get_text("text", sort=True)
            for page in reopened
        )

        assert "test@example.com" not in extracted_text
        assert "Contact:" in extracted_text
    finally:
        reopened.close()


def test_extract_sensitive_text_across_multiple_lines():
    doc = pymupdf.open()
    page = doc.new_page()

    page.insert_text((72, 72), "Contact:")
    page.insert_text((72, 100), "test@example.com")

    page_texts = extract_pdf_pages(doc)

    assert len(page_texts) == 1
    assert "Contact:" in page_texts[0]
    assert "test@example.com" in page_texts[0]

    doc.close()


def test_extract_multiple_sensitive_values_on_same_page():
    doc = pymupdf.open()
    page = doc.new_page()

    page.insert_text(
        (72, 72),
        "Emails: first@example.com and second@example.com"
    )

    page_texts = extract_pdf_pages(doc)

    assert "first@example.com" in page_texts[0]
    assert "second@example.com" in page_texts[0]

    doc.close()


def test_extract_sensitive_text_from_multiple_pages():
    doc = pymupdf.open()

    first_page = doc.new_page()
    first_page.insert_text((72, 72), "first@example.com")

    second_page = doc.new_page()
    second_page.insert_text((72, 72), "second@example.com")

    page_texts = extract_pdf_pages(doc)

    assert len(page_texts) == 2
    assert "first@example.com" in page_texts[0]
    assert "second@example.com" in page_texts[1]

    doc.close()


def test_redaction_removes_sensitive_text_from_multiple_pages(tmp_path):
    doc = pymupdf.open()

    first_page = doc.new_page()
    first_page.insert_text((72, 72), "Contact: first@example.com")

    second_page = doc.new_page()
    second_page.insert_text((72, 72), "Contact: second@example.com")

    for page in doc:
        page_text = page.get_text("text", sort=True)
        detections = redact_document_text(page_text)

        for detection in detect_emails(page_text):
            rectangles = find_character_rectangles(
                page,
                page_text,
                detection.start,
                detection.end
            )

            apply_page_redactions(page, rectangles)

    output_path = tmp_path / "redacted.pdf"
    doc.save(output_path)
    doc.close()

    cleaned_doc = pymupdf.open(output_path)

    cleaned_text = "\n".join(
        page.get_text("text") for page in cleaned_doc
    )

    assert "first@example.com" not in cleaned_text
    assert "second@example.com" not in cleaned_text

    cleaned_doc.close()


def test_redaction_preserves_unrelated_text(tmp_path):
    doc = pymupdf.open()
    page = doc.new_page()

    page.insert_text(
        (72, 72),
        "Name: Alice\nContact: alice@example.com\nDepartment: Security"
    )

    page_text = page.get_text("text", sort=True)

    for detection in detect_emails(page_text):
        rectangles = find_character_rectangles(
            page,
            page_text,
            detection.start,
            detection.end
        )
        apply_page_redactions(page, rectangles)

    output_path = tmp_path / "preserved_text.pdf"
    doc.save(output_path)
    doc.close()

    cleaned_doc = pymupdf.open(output_path)
    cleaned_text = cleaned_doc[0].get_text("text")

    assert "alice@example.com" not in cleaned_text
    assert "Name: Alice" in cleaned_text
    assert "Department: Security" in cleaned_text

    cleaned_doc.close()



def test_debug_pdf_character_mapping():
    doc = pymupdf.open()
    page = doc.new_page()

    page.insert_text(
        (72, 72),
        "Name: Alice\nContact: alice@example.com\nDepartment: Security"
    )

    page_text = page.get_text("text", sort=True)
    characters = extract_page_characters(page)
    character_text = "".join(
        item["character"] for item in characters
    )

    print("\n--- PAGE TEXT ---")
    print(repr(page_text))

    print("\n--- CHARACTER TEXT ---")
    print(repr(character_text))

    print("\n--- LENGTHS ---")
    print("Page text:", len(page_text))
    print("Character text:", len(character_text))

    doc.close()



def test_inspect_pdf_structure_reports_clean_document():
    doc = pymupdf.open()

    try:
        doc.new_page()

        result = inspect_pdf_structure(doc)

        assert result["page_count"] == 1
        assert result["image_count"] == 0
        assert result["annotation_count"] == 0
        assert result["widget_count"] == 0
        assert result["drawing_count"] == 0
        assert result["link_count"] == 0
        assert result["embedded_file_count"] == 0
        assert result["has_toc"] is False
        assert result["metadata_fields"] == ["format"]
        assert result["has_xmp_metadata"] is False

    finally:
        doc.close()


def test_validate_pdf_structure_accepts_clean_document():
    doc = pymupdf.open()

    try:
        doc.new_page()
        structure = inspect_pdf_structure(doc)

        validate_pdf_structure(structure)

    finally:
        doc.close()


def test_validate_pdf_structure_rejects_unsupported_features():
    clean_report = {
        "page_count": 1,
        "image_count": 0,
        "annotation_count": 0,
        "widget_count": 0,
        "drawing_count": 0,
        "link_count": 0,
        "embedded_file_count": 0,
        "has_toc": False,
        "metadata_fields": ["format"],
        "has_xmp_metadata": False,
    }

    unsupported_fields = [
        "image_count",
        "annotation_count",
        "widget_count",
        "drawing_count",
        "link_count",
        "embedded_file_count",
    ]

    for field in unsupported_fields:
        report = clean_report.copy()
        report[field] = 1

        with pytest.raises(ValueError):
            validate_pdf_structure(report)


def test_validate_pdf_structure_rejects_bookmarks():
    report = {
        "page_count": 1,
        "image_count": 0,
        "annotation_count": 0,
        "widget_count": 0,
        "drawing_count": 0,
        "link_count": 0,
        "embedded_file_count": 0,
        "has_toc": True,
        "metadata_fields": ["format"],
        "has_xmp_metadata": False,
    }

    with pytest.raises(ValueError):
        validate_pdf_structure(report)


def test_validate_pdf_structure_rejects_identifying_metadata():
    report = {
        "page_count": 1,
        "image_count": 0,
        "annotation_count": 0,
        "widget_count": 0,
        "drawing_count": 0,
        "link_count": 0,
        "embedded_file_count": 0,
        "has_toc": False,
        "metadata_fields": ["format", "author"],
        "has_xmp_metadata": False,
    }

    with pytest.raises(ValueError):
        validate_pdf_structure(report)


def test_validate_pdf_structure_rejects_xmp_metadata():
    report = {
        "page_count": 1,
        "image_count": 0,
        "annotation_count": 0,
        "widget_count": 0,
        "drawing_count": 0,
        "link_count": 0,
        "embedded_file_count": 0,
        "has_toc": False,
        "metadata_fields": ["format"],
        "has_xmp_metadata": True,
    }

    with pytest.raises(ValueError):
        validate_pdf_structure(report)
