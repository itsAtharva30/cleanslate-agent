"""Tests for header-row detection on raw sheet grids."""

import pandas as pd

from cleanslate.profiling.header import HeaderInfo, detect_header


def grid(rows: list[list]) -> pd.DataFrame:
    """Build a raw grid like read_workbook returns (integer column labels)."""
    return pd.DataFrame(rows, dtype=object)


def test_title_and_blank_row_before_header():
    g = grid(
        [
            ["Q4 Orders Export", None, None],
            [None, None, None],
            ["order_id", "customer", "country"],
            ["0001", "Bruno", "Germany"],
        ]
    )
    assert detect_header(g) == HeaderInfo(2, 3)


def test_header_in_first_row():
    g = grid([["a", "b"], ["x", 1]])
    assert detect_header(g) == HeaderInfo(0, 1)


def test_no_header_all_numeric():
    g = grid([[1, 2], [3, 4]])
    assert detect_header(g) == HeaderInfo(None, 0)


def test_all_blank_grid():
    g = grid([[None, None], ["  ", None]])
    assert detect_header(g) == HeaderInfo(None, None)


def test_empty_grid():
    assert detect_header(pd.DataFrame()) == HeaderInfo(None, None)


def test_header_without_data_is_rejected():
    g = grid([["a", "b"], [None, None]])
    assert detect_header(g) == HeaderInfo(None, 0)


def test_duplicate_names_are_not_a_header():
    g = grid([["a", "a", "b"], ["1", "2", "3"]])
    assert detect_header(g) == HeaderInfo(None, 0)


def test_header_with_numeric_cell_is_rejected():
    g = grid([["id", 5, "name"], [1, "y", 3]])
    assert detect_header(g) == HeaderInfo(None, 0)


def test_two_column_label_sheet_is_not_a_header():
    g = grid([["Total orders", None], ["Revenue", None]])
    assert detect_header(g) == HeaderInfo(None, 0)


def test_header_beyond_scan_cap_is_not_found():
    g = grid(
        [
            [None, None, None],
            [None, None, None],
            [None, None, None],
            ["a", "b", "c"],
            ["1", "2", "3"],
        ]
    )
    assert detect_header(g, max_scan_rows=2) == HeaderInfo(None, 3)
