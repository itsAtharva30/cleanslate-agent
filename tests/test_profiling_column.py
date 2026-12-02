"""Tests for assembling one column profile."""

import datetime as dt

import pytest

from cleanslate.profiling.column import column_name, profile_column
from cleanslate.profiling.models import (
    MAX_VALUE_CHARS,
    ColumnProfile,
    KindCounts,
    ProfileLimits,
)


@pytest.mark.parametrize(
    ("cell", "position", "expected"),
    [
        ("order_id", 0, ("order_id", False)),
        (None, 2, ("column_3", True)),
        ("   ", 0, ("column_1", True)),
        (float("nan"), 1, ("column_2", True)),
        ("  padded ", 0, ("padded", False)),
        (2026, 0, ("2026", False)),
    ],
)
def test_column_name(cell, position, expected):
    assert column_name(cell, position) == expected


def test_long_header_is_clipped():
    p = profile_column(0, "x" * 150, ["a"])
    assert len(p.name) == MAX_VALUE_CHARS


def test_clean_text_column_is_fully_described():
    p = profile_column(0, "country", ["Brazil", "India", "Brazil", None])
    assert p.n_values == 4
    assert p.kinds == KindCounts(text=3, empty=1)
    assert p.distinct_count == 2
    top = [(v.value, v.count) for v in p.top_values]
    assert top == [("Brazil", 2), ("India", 1)]
    shapes = [(s.shape, s.count) for s in p.top_shapes]
    assert shapes == [("Aaaaaa", 2), ("Aaaaa", 1)]
    assert sorted(p.samples) == ["Brazil", "India"]
    assert p.text.count == 3
    assert p.looks_like.n_text == 3
    assert p.numeric is None
    assert p.dates is None
    assert p.pii_suspect is False
    assert p.pii_reasons == []


def test_numeric_column():
    p = profile_column(1, "quantity", [1, 2, 3, None])
    assert p.kinds == KindCounts(integer=3, empty=1)
    assert p.numeric.count == 3
    assert (p.numeric.minimum, p.numeric.maximum) == (1, 3)
    assert p.dates is None
    assert p.text is None
    assert p.looks_like is None
    assert p.top_shapes == []
    assert [v.value for v in p.top_values] == ["1", "2", "3"]
    assert sorted(p.samples) == ["1", "2", "3"]


def test_pii_column_withholds_contents():
    p = profile_column(2, "email", ["a@b.com", "c@d.org"])
    assert p.pii_suspect is True
    assert p.pii_reasons == ["header: email", "values: email-like (2/2)"]
    assert p.top_values == []
    assert p.top_shapes == []
    assert p.numeric is None
    assert p.dates is None
    assert p.samples == ["*@*.***"]
    assert p.n_values == 2
    assert p.kinds == KindCounts(text=2)
    assert p.distinct_count == 2
    assert p.text.count == 2


def test_pii_numeric_column_withholds_the_numeric_summary():
    p = profile_column(0, "phone", [9876543210, 5551234567])
    assert p.pii_suspect is True
    assert p.pii_reasons == ["header: phone"]
    assert p.numeric is None
    assert p.samples == ["**********"]
    assert p.kinds == KindCounts(integer=2)
    dumped = p.model_dump_json()
    assert "9876543210" not in dumped
    assert "5551234567" not in dumped


def test_pii_date_column_withholds_the_date_summary():
    p = profile_column(0, "dob", [dt.date(1990, 1, 2), dt.date(1985, 5, 6)])
    assert p.pii_suspect is True
    assert p.pii_reasons == ["header: dob"]
    assert p.dates is None
    assert p.samples == ["****-**-**"]
    assert p.kinds == KindCounts(date=2)


def test_pii_profile_json_has_no_raw_values():
    values = ["Bruno Smith", "Anna Lee", "  Bruno Smith  "]
    p = profile_column(0, "customer", values)
    assert p.pii_suspect is True
    dumped = p.model_dump_json()
    for raw in ("Bruno", "Smith", "Anna", "Lee"):
        assert raw not in dumped


def test_limits_are_respected():
    limits = ProfileLimits(max_top_values=2, max_samples=1)
    p = profile_column(0, "item", [f"v{i}" for i in range(10)], limits)
    assert len(p.top_values) == 2
    assert len(p.samples) == 1


def test_distinct_cap_is_passed_through():
    limits = ProfileLimits(distinct_cap=2)
    p = profile_column(0, "item", ["a", "b", "c"], limits)
    assert p.distinct_count == 2
    assert p.distinct_capped is True


def test_generated_name_and_position():
    p = profile_column(3, None, ["x"])
    assert p.position == 3
    assert p.name == "column_4"
    assert p.name_generated is True


def test_profile_round_trips_through_json():
    p = profile_column(0, "country", ["Brazil", None, "India"])
    assert ColumnProfile.model_validate_json(p.model_dump_json()) == p


def test_empty_column():
    p = profile_column(0, "a", [])
    assert p.n_values == 0
    assert p.kinds == KindCounts()
    assert p.numeric is None
    assert p.dates is None
    assert p.text is None
    assert p.looks_like is None
    assert p.top_values == []
    assert p.top_shapes == []
    assert p.samples == []
    assert p.pii_suspect is False
