
from pathlib import Path

import pymupdf

from app.services.pdf_processor import process_pdf_file


with pymupdf.open() as document:

    page = document.new_page()

    page.insert_text(
        (50, 50),
        "RedactX PDF Security Test",
        fontsize=16
    )

    page.insert_text(
        (50, 90),
        "Email: alice@example.com"
    )

    page.insert_text(
        (50, 120),
        "Phone: +91 9876543210"
    )

    page.insert_text(
        (50, 150),
        "Server IP: 192.168.1.10"
    )

    content = document.tobytes()


output_dir = Path("pdf_test_outputs")

report = process_pdf_file(
    filename="test.pdf",
    file_content=content,
    output_dir=output_dir
)

print("PDF PROCESSING SUCCESSFUL")
print(report)

output_path = output_dir / report.output_filename

with pymupdf.open(output_path) as document:

    text = "\n".join(
        page.get_text() for page in document
    )

    print("\nREMAINING TEXT:")
    print(text)

    assert "alice@example.com" not in text
    assert "9876543210" not in text
    assert "192.168.1.10" not in text

    assert "RedactX PDF Security Test" in text
    assert report.total_redactions == 3

print("\nALL PDF CHECKS PASSED")
