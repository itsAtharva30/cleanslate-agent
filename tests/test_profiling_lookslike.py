"""Tests for the 'looks like' layer."""

import pytest
from pydantic import ValidationError

from cleanslate.profiling.lookslike import looks_like
from cleanslate.profiling.models import (
    MAX_TOP_VALUES,
    ColumnProfile,
    DateFormatEvidence,
    KindCounts,
    LooksLikeSummary,
)


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("5", 1),
        ("-5", 1),
        ("+3.5", 1),
        ("1,234", 1),
        ("1,234.50", 1),
        (" 42 ", 1),
        ("1,23", 0),
        ("abc", 0),
        ("1e5", 0),
    ],
)
def test_number_like(text, expected):
    assert looks_like([text]).n_number_like == expected


def test_leading_zero_numbers():
    s = looks_like(["0001", "0.5", "10", "007.5"])
    assert s.n_number_like == 4
    assert s.n_leading_zero == 2


def test_iso_dates():
    s = looks_like(["2026-04-08", "2026-05-09"])
    assert s.n_date_like == 2
    assert [(f.shape, f.count) for f in s.date_formats] == [("9999-99-99", 2)]


def test_padded_date_still_looks_like_a_date():
    assert looks_like([" 2026-04-08 "]).n_date_like == 1


def test_day_first_evidence():
    f = looks_like(["15/06/2026", "14/08/2026"]).date_formats[0]
    assert (f.count, f.day_first) == (2, 2)
    assert (f.month_first, f.ambiguous, f.impossible) == (0, 0, 0)


def test_month_first_evidence():
    f = looks_like(["06/15/2026"]).date_formats[0]
    assert f.month_first == 1


def test_ambiguous_evidence():
    f = looks_like(["03/04/2026"]).date_formats[0]
    assert f.ambiguous == 1


def test_impossible_evidence():
    f = looks_like(["45/06/2026", "13/14/2026", "00/05/2026"]).date_formats[0]
    assert (f.count, f.impossible) == (3, 3)


def test_other_separators_are_separate_formats():
    s = looks_like(["15.06.2026", "15-06-2026"])
    assert {f.shape for f in s.date_formats} == {"99.99.9999", "99-99-9999"}


def test_mixed_separators_are_not_a_date():
    assert looks_like(["15/06-2026"]).n_date_like == 0


def test_text_without_resemblance():
    s = looks_like(["abc", 5, None])
    assert s.n_text == 1
    assert (s.n_number_like, s.n_date_like, s.date_formats) == (0, 0, [])


def test_no_text_cells_gives_none():
    assert looks_like([5, None, "  ", 2.5]) is None


def test_no_values():
    assert looks_like([]) is None


def test_column_profile_accepts_looks_like():
    summary = looks_like(["2026-04-08"])
    column = ColumnProfile(
        position=0,
        name="order_date",
        n_values=1,
        kinds=KindCounts(text=1),
        distinct_count=1,
        looks_like=summary,
    )
    again = ColumnProfile.model_validate_json(column.model_dump_json())
    assert again.looks_like == summary


def test_too_many_date_formats_are_rejected():
    formats = [
        DateFormatEvidence(shape=f"s{i}", count=1) for i in range(MAX_TOP_VALUES + 1)
    ]
    with pytest.raises(ValidationError):
        LooksLikeSummary(n_text=1, date_formats=formats)
