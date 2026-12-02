"""Tests for PII-suspect detection and masking."""

import pytest

from cleanslate.profiling.models import MAX_VALUE_CHARS
from cleanslate.profiling.pii import detect_pii, header_hints, mask_value


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("customer_email", ["customer", "email"]),
        ("emailAddress", ["email", "address"]),
        ("E-mail", ["mail"]),
        ("order_id", []),
        ("country", []),
        ("Phone Number", ["phone"]),
        ("FirstName", ["name"]),
        ("name_name", ["name"]),
        (3, []),
    ],
)
def test_header_hints(name, expected):
    assert header_hints(name) == expected


def test_email_values_flag_a_neutral_header():
    result = detect_pii("contact", ["a@b.com", "c@d.org"])
    assert result.suspect is True
    assert result.reasons == ["values: email-like (2/2)"]


def test_a_single_email_among_many_flags_the_column():
    result = detect_pii("notes", ["hello"] * 9 + ["x@y.com"])
    assert result.suspect is True
    assert result.reasons == ["values: email-like (1/10)"]


def test_phone_values_flag_a_neutral_header():
    values = ["+91 98765 43210", "(555) 123-4567", "9876543210"]
    result = detect_pii("contact", values)
    assert result.reasons == ["values: phone-like (3/3)"]


def test_phone_like_minority_is_not_flagged():
    result = detect_pii("contact", ["9876543210"] + ["abc"] * 9)
    assert result.suspect is False


def test_dates_are_not_phone_numbers():
    values = ["2026-04-08", "15-06-2026", "15/06/2026"]
    assert detect_pii("when", values).suspect is False


def test_short_numbers_and_decimals_are_not_phone_numbers():
    assert detect_pii("amount", ["0001", "89.69", "123456"]).suspect is False


def test_header_alone_flags_the_column():
    result = detect_pii("customer", ["Bruno Smith"])
    assert result.suspect is True
    assert result.reasons == ["header: customer"]


def test_header_and_values_both_give_reasons():
    result = detect_pii("email", ["a@b.com"])
    assert result.reasons == ["header: email", "values: email-like (1/1)"]


def test_clean_column_is_not_flagged():
    result = detect_pii("country", ["Brazil", None, 5])
    assert result.suspect is False
    assert result.reasons == []


def test_no_values_and_a_clean_header():
    result = detect_pii("country", [])
    assert result.suspect is False
    assert result.reasons == []


def test_numbers_stored_as_numbers_are_not_examined():
    # Documented limitation: only text cells are pattern-checked.
    assert detect_pii("contact", [9876543210, 5551234567]).suspect is False


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("Bruno Smith", "***** *****"),
        ("bruno.smith1@example.com", "*****.******@*******.***"),
        ("+91 98765 43210", "+** ***** *****"),
        ("", ""),
        ("Ünï", "***"),
        (5, "*"),
        (2.5, "*.*"),
    ],
)
def test_mask_value(value, expected):
    assert mask_value(value) == expected


def test_mask_value_is_clipped():
    masked = mask_value("x" * 150)
    assert len(masked) == MAX_VALUE_CHARS
    assert set(masked) == {"*"}
