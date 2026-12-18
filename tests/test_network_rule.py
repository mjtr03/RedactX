
import pytest

from app.rules.network_rule import detect_ip_addresses


def test_detect_ipv4():
    text = "Server: 192.168.1.10"

    results = detect_ip_addresses(text)

    assert len(results) == 1
    assert text[results[0].start:results[0].end] == "192.168.1.10"
    assert results[0].category == "ip_address"
    assert results[0].replacement == "[IP ADDRESS REDACTED]"


def test_detect_public_ipv4():
    text = "Server: 8.8.8.8"

    results = detect_ip_addresses(text)

    assert len(results) == 1
    assert text[results[0].start:results[0].end] == "8.8.8.8"


def test_detect_loopback_ipv4():
    text = "Address: 127.0.0.1"

    results = detect_ip_addresses(text)

    assert len(results) == 1


def test_detect_ipv6():
    text = "Address: 2001:db8::1"

    results = detect_ip_addresses(text)

    assert len(results) == 1
    assert text[results[0].start:results[0].end] == "2001:db8::1"


def test_detect_ipv6_loopback():
    text = "Address: ::1"

    results = detect_ip_addresses(text)

    assert len(results) == 1
    assert text[results[0].start:results[0].end] == "::1"


def test_detect_multiple_addresses_in_order():
    text = "192.168.1.1 then 2001:db8::1 then 8.8.8.8"

    results = detect_ip_addresses(text)

    assert len(results) == 3

    extracted = [
        text[result.start:result.end]
        for result in results
    ]

    assert extracted == [
        "192.168.1.1",
        "2001:db8::1",
        "8.8.8.8"
    ]


def test_ignore_invalid_ipv4():
    assert detect_ip_addresses("999.999.999.999") == []


def test_ignore_invalid_octet():
    assert detect_ip_addresses("192.168.1.300") == []


def test_empty_text():
    assert detect_ip_addresses("") == []


def test_non_string_input():
    with pytest.raises(TypeError):
        detect_ip_addresses(123)
