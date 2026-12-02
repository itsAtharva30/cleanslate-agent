"""Tests for the text summary."""

from cleanslate.profiling.textstats import text_summary


def test_basic_counts():
    s = text_summary(["Ab", " cd ", "e  f", "XY", "gh"])
    assert s.count == 5
    assert s.min_length == 2
    assert s.max_length == 4
    assert s.n_edge_whitespace == 1
    assert s.n_multi_space == 1
    assert s.n_all_upper == 1
    assert s.n_all_lower == 3


def test_digit_only_text_is_neither_upper_nor_lower():
    s = text_summary(["0001"])
    assert s.count == 1
    assert (s.min_length, s.max_length) == (4, 4)
    assert s.n_all_upper == 0
    assert s.n_all_lower == 0


def test_only_text_cells_are_counted():
    assert text_summary([1, None, "  ", "", 2.5, True]) is None


def test_text_in_a_mixed_column():
    s = text_summary(["a", 5, None, "  "])
    assert s.count == 1


def test_no_values():
    assert text_summary([]) is None
