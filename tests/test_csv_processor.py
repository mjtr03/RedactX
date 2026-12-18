
import csv
import io

import pytest

from app.services.csv_processor import (
    MAX_TEXT_FILE_SIZE,
    process_csv_file,
)


def read_output(path):
    with path.open("r", encoding="utf-8", newline="") as file:
        return list(csv.reader(file))


def test_csv_redacts_sensitive_information(tmp_path):
    content = (
        b"Name,Email,Phone\r\n"
        b"Alice,alice@example.com,9876543210\r\n"
    )

    report = process_csv_file(
        "users.csv", content, tmp_path
    )

    rows = read_output(tmp_path / report.output_filename)

    assert rows[0] == ["Name", "Email", "Phone"]
    assert rows[1][0] == "Alice"
    assert rows[1][1] == "[EMAIL REDACTED]"
    assert rows[1][2] == "[PHONE REDACTED]"
    assert report.total_redactions == 2


def test_csv_preserves_quoted_commas(tmp_path):
    content = (
        'Name,Notes\n'
        'Alice,"Lives in Bengaluru, India"\n'
    ).encode("utf-8")

    report = process_csv_file(
        "users.csv", content, tmp_path
    )

    rows = read_output(tmp_path / report.output_filename)

    assert rows[1][1] == "Lives in Bengaluru, India"


def test_csv_preserves_multiline_cells(tmp_path):
    content = (
        'Name,Notes\n'
        'Alice,"First line\nSecond line"\n'
    ).encode("utf-8")

    report = process_csv_file(
        "users.csv", content, tmp_path
    )

    rows = read_output(tmp_path / report.output_filename)

    assert rows[1][1] == "First line\nSecond line"


def test_csv_preserves_empty_cells(tmp_path):
    content = b"Name,Email,Phone\nAlice,,9876543210\n"

    report = process_csv_file(
        "users.csv", content, tmp_path
    )

    rows = read_output(tmp_path / report.output_filename)

    assert rows[1][1] == ""
    assert rows[1][2] == "[PHONE REDACTED]"


def test_csv_supports_utf8_bom(tmp_path):
    content = b"\xef\xbb\xbfName,Email\nAlice,alice@example.com\n"

    report = process_csv_file(
        "users.csv", content, tmp_path
    )

    rows = read_output(tmp_path / report.output_filename)

    assert rows[0] == ["Name", "Email"]
    assert rows[1][1] == "[EMAIL REDACTED]"


def test_csv_rejects_wrong_extension(tmp_path):
    with pytest.raises(ValueError):
        process_csv_file("users.txt", b"hello", tmp_path)


def test_csv_rejects_empty_filename(tmp_path):
    with pytest.raises(ValueError):
        process_csv_file(" ", b"hello", tmp_path)


def test_csv_rejects_non_bytes_content(tmp_path):
    with pytest.raises(TypeError):
        process_csv_file("users.csv", "hello", tmp_path)


def test_csv_rejects_oversized_file(tmp_path):
    content = b"A" * (MAX_TEXT_FILE_SIZE + 1)

    with pytest.raises(ValueError):
        process_csv_file("large.csv", content, tmp_path)


def test_csv_rejects_invalid_utf8(tmp_path):
    with pytest.raises(ValueError):
        process_csv_file("invalid.csv", b"\xff\xfe\xfa", tmp_path)


def test_csv_generates_safe_output_filename(tmp_path):
    report = process_csv_file(
        "../../malicious.csv", b"Name\nAlice\n", tmp_path
    )

    assert "/" not in report.output_filename
    assert "\\" not in report.output_filename
    assert report.output_filename.endswith("_redacted.csv")


def test_csv_report_does_not_expose_sensitive_values(tmp_path):
    report = process_csv_file(
        "private.csv",
        b"Email\nalice@example.com\n",
        tmp_path
    )

    assert "alice@example.com" not in repr(report)


def test_csv_reports_correct_output_size(tmp_path):
    content = b"Name,Email\nAlice,alice@example.com\n"

    report = process_csv_file(
        "users.csv", content, tmp_path
    )

    output_path = tmp_path / report.output_filename

    assert report.original_size == len(content)
    assert report.output_size == output_path.stat().st_size


def test_csv_creates_output_directory(tmp_path):
    output_dir = tmp_path / "new_folder"

    process_csv_file(
        "users.csv", b"Name\nAlice\n", output_dir
    )

    assert output_dir.exists()
