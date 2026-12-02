"""Tests for frequent values and value shapes."""

import pytest

from cleanslate.profiling.frequent import top_shapes, top_values, value_shape
from cleanslate.profiling.models import MAX_TOP_VALUES, MAX_VALUE_CHARS


def pairs_v(result):
    return [(v.value, v.count) for v in result]


def pairs_s(result):
    return [(s.shape, s.count) for s in result]


def test_top_values_basic():
    values = ["a", "b", "a", None, "  ", "a", "b", "c"]
    assert pairs_v(top_values(values, limit=2)) == [("a", 3), ("b", 2)]


def test_top_values_tie_is_broken_alphabetically():
    assert pairs_v(top_values(["b", "a"])) == [("a", 1), ("b", 1)]


def test_top_values_skip_blank_and_whitespace():
    assert top_values([None, "", "  ", float("nan")]) == []


def test_top_values_numbers_are_shown_as_text():
    assert pairs_v(top_values([5, 5, 2.5])) == [("5", 2), ("2.5", 1)]


def test_top_values_keep_kinds_separate():
    result = top_values([5, "5"])
    assert len(result) == 2
    assert all(v.count == 1 for v in result)


def test_top_values_limit_zero():
    assert top_values(["a"], limit=0) == []


def test_top_values_default_limit_is_ten():
    values = [f"v{i:02d}" for i in range(12)]
    assert len(top_values(values)) == 10


def test_top_values_limit_is_clamped_to_hard_cap():
    values = [f"v{i:02d}" for i in range(25)]
    assert len(top_values(values, limit=50)) == MAX_TOP_VALUES


def test_top_values_long_value_is_clipped():
    result = top_values(["x" * 150])
    assert len(result[0].value) == MAX_VALUE_CHARS


def test_top_values_cap_stops_tracking_new_values():
    result = top_values(["a", "b", "c", "a", "d"], distinct_cap=2)
    assert pairs_v(result) == [("a", 2), ("b", 1)]


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("AB-123", "AA-999"),
        ("Bruno Smith", "Aaaaa Aaaaa"),
        ("2026-04-08", "9999-99-99"),
        ("15/06/2026", "99/99/9999"),
        ("", ""),
        ("Ünï", "Aaa"),
    ],
)
def test_value_shape(text, expected):
    assert value_shape(text) == expected


def test_top_shapes_separate_date_formats():
    values = ["2026-04-08"] * 3 + ["15/06/2026"]
    assert pairs_s(top_shapes(values)) == [("9999-99-99", 3), ("99/99/9999", 1)]


def test_top_shapes_use_text_cells_only():
    assert pairs_s(top_shapes([5, None, "ab", " "])) == [("aa", 1)]


def test_top_shapes_tie_is_broken_by_shape():
    assert pairs_s(top_shapes(["bb", "AA"])) == [("AA", 1), ("aa", 1)]
