
from pathlib import Path

import pytest

from app.services.txt_processor import (
    MAX_TEXT_FILE_SIZE,
    process_txt_file,
)


def test_process_txt_file_redacts_sensitive_data(tmp_path):
    content = (
        b"Contact alice@example.com. "
        b"Phone: 9876543210"
    )

    report = process_txt_file(
        filename="sample.txt",
        file_content=content,
        output_dir=tmp_path
    )

    output_path = tmp_path / report.output_filename
    cleaned_text = output_path.read_text(encoding="utf-8")

    assert "alice@example.com" not in cleaned_text
    assert "9876543210" not in cleaned_text
    assert "[EMAIL REDACTED]" in cleaned_text
    assert "[PHONE REDACTED]" in cleaned_text
    assert report.total_redactions == 2


def test_process_txt_file_returns_correct_sizes(tmp_path):
    content = b"Contact alice@example.com"

    report = process_txt_file(
        "sample.txt", content, tmp_path
    )

    output_path = tmp_path / report.output_filename

    assert report.original_size == len(content)
    assert report.output_size == output_path.stat().st_size


def test_process_txt_file_creates_output_directory(tmp_path):
    output_dir = tmp_path / "new_folder"

    process_txt_file(
        "sample.txt",
        b"Hello world",
        output_dir
    )

    assert output_dir.exists()


def test_process_txt_file_rejects_wrong_extension(tmp_path):
    with pytest.raises(ValueError):
        process_txt_file(
            "sample.pdf",
            b"Hello",
            tmp_path
        )


def test_process_txt_file_rejects_empty_filename(tmp_path):
    with pytest.raises(ValueError):
        process_txt_file(
            " ",
            b"Hello",
            tmp_path
        )


def test_process_txt_file_rejects_non_bytes_content(tmp_path):
    with pytest.raises(TypeError):
        process_txt_file(
            "sample.txt",
            "Hello",
            tmp_path
        )


def test_process_txt_file_rejects_oversized_file(tmp_path):
    content = b"A" * (MAX_TEXT_FILE_SIZE + 1)

    with pytest.raises(ValueError):
        process_txt_file(
            "large.txt",
            content,
            tmp_path
        )


def test_process_txt_file_rejects_invalid_utf8(tmp_path):
    content = b"\xff\xfe\xfa"

    with pytest.raises(ValueError):
        process_txt_file(
            "invalid.txt",
            content,
            tmp_path
        )


def test_process_txt_file_supports_utf8_bom(tmp_path):
    content = b"\xef\xbb\xbfHello world"

    report = process_txt_file(
        "bom.txt",
        content,
        tmp_path
    )

    cleaned_text = (
        tmp_path / report.output_filename
    ).read_text(encoding="utf-8")

    assert cleaned_text == "Hello world"


def test_output_filename_is_generated_safely(tmp_path):
    report = process_txt_file(
        "../../malicious.txt",
        b"Hello world",
        tmp_path
    )

    assert "/" not in report.output_filename
    assert "\\" not in report.output_filename
    assert report.output_filename.endswith("_redacted.txt")


def test_report_does_not_contain_sensitive_values(tmp_path):
    secret = b"alice@example.com"

    report = process_txt_file(
        "private.txt",
        secret,
        tmp_path
    )

    report_text = repr(report)

    assert "alice@example.com" not in report_text
