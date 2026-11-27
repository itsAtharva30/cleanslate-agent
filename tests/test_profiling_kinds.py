"""Tests for the value-kind classifier."""

import datetime as dt

import pandas as pd
import pytest

from cleanslate.profiling.kinds import Kind, classify_value, count_kinds
from cleanslate.profiling.models import KindCounts


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (None, Kind.EMPTY),
        (float("nan"), Kind.EMPTY),
        (pd.NaT, Kind.EMPTY),
        ("", Kind.EMPTY),
        ("   ", Kind.WHITESPACE),
        ("\t\n", Kind.WHITESPACE),
        ("0001", Kind.TEXT),
        ("2026-04-08", Kind.TEXT),
        ("15/06/2026", Kind.TEXT),
        ("abc", Kind.TEXT),
        (5, Kind.INTEGER),
        (0, Kind.INTEGER),
        (89.69, Kind.FLOATING),
        (3.0, Kind.FLOATING),
        (True, Kind.BOOLEAN),
        (False, Kind.BOOLEAN),
        (dt.datetime(2026, 4, 8), Kind.DATE),
        (dt.date(2026, 4, 8), Kind.DATE),
        (pd.Timestamp("2026-04-08"), Kind.DATE),
    ],
)
def test_classify_value(value, expected):
    assert classify_value(value) == expected


def test_kind_values_match_kindcounts_fields():
    assert {k.value for k in Kind} == set(KindCounts.model_fields)


def test_count_kinds_mixed():
    values = ["a", "  ", None, 1, 2.5, True, dt.date(2026, 1, 1), ""]
    counts = count_kinds(values)
    assert counts == KindCounts(
        text=1,
        whitespace=1,
        empty=2,
        integer=1,
        floating=1,
        boolean=1,
        date=1,
    )
    assert counts.total == len(values)


def test_count_kinds_empty_input():
    assert count_kinds([]) == KindCounts()
