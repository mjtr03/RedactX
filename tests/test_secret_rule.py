
import pytest

from app.rules.secret_rule import detect_secrets


def test_detect_aws_access_key():
    text = "AWS key: AKIA1234567890ABCDEF"

    results = detect_secrets(text)

    assert len(results) == 1
    assert text[results[0].start:results[0].end] == "AKIA1234567890ABCDEF"
    assert results[0].category == "aws_access_key_id"
    assert results[0].replacement == "[SECRET REDACTED]"


def test_detect_temporary_aws_access_key():
    text = "AWS key: ASIA1234567890ABCDEF"

    results = detect_secrets(text)

    assert len(results) == 1
    assert results[0].category == "aws_access_key_id"


def test_detect_github_token():
    fake_token = "ghp_" + "a" * 30
    text = f"GitHub token: {fake_token}"

    results = detect_secrets(text)

    assert len(results) == 1
    assert text[results[0].start:results[0].end] == fake_token
    assert results[0].category == "github_token"


def test_detect_quoted_api_key_assignment():
    text = 'api_key = "exampleSecret123456"'

    results = detect_secrets(text)

    assert len(results) == 1
    assert text[results[0].start:results[0].end] == "exampleSecret123456"
    assert results[0].category == "credential_assignment"


def test_detect_password_assignment():
    text = "password: mySecretPassword123"

    results = detect_secrets(text)

    assert len(results) == 1
    assert text[results[0].start:results[0].end] == "mySecretPassword123"


def test_no_secrets():
    assert detect_secrets("Nothing sensitive here") == []


def test_empty_text():
    assert detect_secrets("") == []


def test_non_string_input():
    with pytest.raises(TypeError):
        detect_secrets(123)


def test_detect_rsa_private_key_block():
    text = (
        "-----BEGIN RSA PRIVATE KEY-----\n"
        "FAKE_PRIVATE_KEY_CONTENT_12345\n"
        "-----END RSA PRIVATE KEY-----"
    )

    results = detect_secrets(text)

    assert len(results) == 1
    assert results[0].category == "private_key_block"
    assert results[0].replacement == "[PRIVATE KEY REDACTED]"
    assert text[results[0].start:results[0].end] == text


def test_detect_generic_private_key_block():
    text = (
        "-----BEGIN PRIVATE KEY-----\n"
        "FAKE_KEY_CONTENT_123456\n"
        "-----END PRIVATE KEY-----"
    )

    results = detect_secrets(text)

    assert len(results) == 1
    assert results[0].category == "private_key_block"


def test_ignore_mismatched_private_key_headers():
    text = (
        "-----BEGIN RSA PRIVATE KEY-----\n"
        "FAKE_KEY_CONTENT_123456\n"
        "-----END EC PRIVATE KEY-----"
    )

    results = detect_secrets(text)

    assert not any(
        result.category == "private_key_block"
        for result in results
    )
