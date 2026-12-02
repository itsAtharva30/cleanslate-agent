"""Tests for numeric and date summaries."""

import datetime as dt

import pandas as pd
import pytest

from cleanslate.profiling.summaries import date_summary, numeric_summary


def test_numeric_basic():
    s = numeric_summary([1, 2, 3, 4, 5])
    assert s.count == 5
    assert s.minimum == 1
    assert s.maximum == 5
    assert s.mean == pytest.approx(3.0)
    assert s.median == pytest.approx(3.0)
    assert s.q1 == pytest.approx(2.0)
    assert s.q3 == pytest.approx(4.0)


def test_numeric_even_count_interpolates():
    s = numeric_summary([1, 2, 3, 4])
    assert s.median == pytest.approx(2.5)
    assert s.q1 == pytest.approx(1.75)
    assert s.q3 == pytest.approx(3.25)


def test_numeric_ignores_blanks_text_and_booleans():
    s = numeric_summary([1, "a", None, True, 3.0, "  ", float("nan")])
    assert s.count == 2
    assert s.minimum == 1
    assert s.maximum == 3


def test_numeric_single_value():
    s = numeric_summary([5])
    assert s.count == 1
    assert (s.minimum, s.maximum, s.q1, s.q3) == (5, 5, 5, 5)


def test_numeric_skips_infinite_values():
    s = numeric_summary([1, float("inf"), 3])
    assert s.count == 2
    assert s.maximum == 3


def test_numeric_text_numbers_are_not_numbers():
    assert numeric_summary(["1", "2"]) is None


def test_numeric_no_values():
    assert numeric_summary([]) is None


def test_date_summary_mixed_date_types():
    values = [
        dt.date(2026, 4, 8),
        dt.datetime(2026, 1, 2, 13, 30),
        pd.Timestamp("2026-06-01"),
        None,
    ]
    s = date_summary(values)
    assert s.count == 3
    assert s.earliest == "2026-01-02"
    assert s.latest == "2026-06-01"


def test_date_summary_ignores_text_dates():
    assert date_summary(["2026-04-08", "15/06/2026"]) is None


def test_date_summary_no_values():
    assert date_summary([]) is None
