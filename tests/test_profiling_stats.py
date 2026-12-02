"""Tests for per-column counts."""

from cleanslate.profiling.models import KindCounts
from cleanslate.profiling.stats import column_counts


def test_kinds_and_total():
    values = ["a", "b", "a", None, "  ", 1, 2.5]
    result = column_counts(values)
    assert result.n_values == 7
    assert result.kinds == KindCounts(
        text=3, empty=1, whitespace=1, integer=1, floating=1
    )
    assert result.kinds.total == result.n_values


def test_distinct_counts_unique_non_blank_values():
    result = column_counts(["a", "b", "a", None, "  ", 1, 2.5])
    assert result.distinct_count == 4
    assert result.distinct_capped is False


def test_blank_and_whitespace_are_not_distinct():
    result = column_counts(["a", None, "", "  "])
    assert result.distinct_count == 1


def test_distinct_is_case_and_space_sensitive():
    result = column_counts(["Germany", "germany", "Germany "])
    assert result.distinct_count == 3


def test_same_number_in_different_kinds_is_distinct():
    result = column_counts([1, 1.0, True])
    assert result.distinct_count == 3


def test_distinct_cap_reached():
    result = column_counts(["a", "b", "c", "d", "e"], distinct_cap=3)
    assert result.distinct_count == 3
    assert result.distinct_capped is True
    assert result.n_values == 5


def test_distinct_cap_exactly_met_is_not_capped():
    result = column_counts(["a", "b", "c", "a"], distinct_cap=3)
    assert result.distinct_count == 3
    assert result.distinct_capped is False


def test_empty_input():
    result = column_counts([])
    assert result.n_values == 0
    assert result.kinds == KindCounts()
    assert result.distinct_count == 0
    assert result.distinct_capped is False
