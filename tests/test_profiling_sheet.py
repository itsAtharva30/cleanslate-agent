"""Tests for profiling one sheet."""

import pandas as pd

from cleanslate.profiling import sheet as sheet_module
from cleanslate.profiling.models import ProfileLimits, SheetProfile
from cleanslate.profiling.sheet import profile_sheet

NO_HEADER = "No header row detected; columns are named by position."


def grid(rows: list[list]) -> pd.DataFrame:
    return pd.DataFrame(rows, dtype=object)


def test_table_below_a_title():
    g = grid(
        [
            ["Q4 Orders Export", None, None],
            [None, None, None],
            ["id", "name", "country"],
            ["0001", "Ann", "Brazil"],
            ["0002", "Bob", "India"],
        ]
    )
    s = profile_sheet("Orders", "visible", g)
    assert (s.name, s.state) == ("Orders", "visible")
    assert (s.header_row, s.first_data_row) == (2, 3)
    assert (s.n_data_rows, s.n_cols) == (2, 3)
    assert [c.name for c in s.columns] == ["id", "name", "country"]
    assert [c.position for c in s.columns] == [0, 1, 2]
    assert s.columns[1].pii_suspect is True
    assert s.columns[0].pii_suspect is False
    assert s.duplicate_rows == 0
    assert s.warnings == []
    assert "Q4 Orders Export" not in s.model_dump_json()


def test_sheet_without_a_header():
    s = profile_sheet("Data", "visible", grid([[1, 2], [3, 4], [5, 6]]))
    assert s.header_row is None
    assert s.first_data_row == 0
    assert s.n_data_rows == 3
    assert [c.name for c in s.columns] == ["column_1", "column_2"]
    assert all(c.name_generated for c in s.columns)
    assert s.warnings == [NO_HEADER]
    assert s.columns[0].numeric.count == 3


def test_all_blank_sheet():
    s = profile_sheet("Blank", "visible", grid([[None, None], ["  ", None]]))
    assert s.header_row is None
    assert s.first_data_row is None
    assert (s.n_data_rows, s.n_cols) == (0, 2)
    assert [c.name for c in s.columns] == ["column_1", "column_2"]
    assert all(c.n_values == 0 for c in s.columns)
    assert s.duplicate_rows == 0
    assert s.warnings == []


def test_empty_grid():
    s = profile_sheet("Empty", "visible", pd.DataFrame())
    assert (s.n_data_rows, s.n_cols) == (0, 0)
    assert s.columns == []
    assert s.duplicate_rows == 0


def test_blank_header_cell_gets_a_generated_name():
    g = grid([["id", None, "name"], ["1", "x", "y"], ["2", "z", "w"]])
    s = profile_sheet("T", "visible", g)
    assert [c.name for c in s.columns] == ["id", "column_2", "name"]
    assert [c.name_generated for c in s.columns] == [False, True, False]
    assert s.n_data_rows == 2


def test_duplicate_rows_are_counted():
    g = grid([["a", "b"], ["x", "1"], ["x", "1"], ["y", "2"], ["x", "1"]])
    s = profile_sheet("T", "visible", g)
    assert s.n_data_rows == 4
    assert s.duplicate_rows == 2


def test_duplicates_compare_kind_and_text():
    g = grid([["a", "b"], [5, "x"], ["5", "x"], [5, "x"]])
    assert profile_sheet("T", "visible", g).duplicate_rows == 1


def test_blank_rows_are_not_duplicates():
    g = grid([["a", "b"], ["x", "1"], [None, None], [None, None], ["x", "1"]])
    s = profile_sheet("T", "visible", g)
    assert s.n_data_rows == 4
    assert s.duplicate_rows == 1


def test_missing_values_compare_equal():
    g = grid([["a", "b"], ["x", None], ["x", float("nan")]])
    assert profile_sheet("T", "visible", g).duplicate_rows == 1


def test_duplicate_cap_exceeded(monkeypatch):
    monkeypatch.setattr(sheet_module, "DUPLICATE_ROW_CAP", 2)
    g = grid([["a", "b"], ["x", "1"], ["y", "2"], ["z", "3"]])
    s = profile_sheet("T", "visible", g)
    assert s.duplicate_rows is None
    assert s.warnings == ["Duplicate rows not computed: more than 2 data rows."]


def test_duplicate_cap_exactly_met(monkeypatch):
    monkeypatch.setattr(sheet_module, "DUPLICATE_ROW_CAP", 3)
    g = grid([["a", "b"], ["x", "1"], ["y", "2"], ["z", "3"]])
    s = profile_sheet("T", "visible", g)
    assert s.duplicate_rows == 0
    assert s.warnings == []


def test_limits_reach_the_columns():
    limits = ProfileLimits(max_top_values=1, max_samples=1)
    g = grid([["a", "b"], ["x", "p"], ["y", "q"], ["z", "r"]])
    s = profile_sheet("T", "visible", g, limits)
    assert len(s.columns[0].top_values) == 1
    assert len(s.columns[0].samples) == 1


def test_header_scan_limit_is_used():
    g = grid(
        [
            [None, None],
            [None, None],
            [None, None],
            ["a", "b"],
            ["x", "y"],
        ]
    )
    assert profile_sheet("T", "visible", g).header_row == 3
    limited = profile_sheet("T", "visible", g, ProfileLimits(header_scan_rows=2))
    assert limited.header_row is None
    assert limited.first_data_row == 3
    assert limited.n_data_rows == 2
    assert limited.warnings == [NO_HEADER]


def test_sheet_profile_round_trips_through_json():
    g = grid([["id", "country"], ["0001", "Brazil"], ["0002", None]])
    s = profile_sheet("T", "hidden", g)
    assert SheetProfile.model_validate_json(s.model_dump_json()) == s


def test_suspect_values_do_not_reach_the_sheet_json():
    g = grid([["customer", "qty"], ["Bruno Smith", 1], ["Anna Lee", 2]])
    s = profile_sheet("T", "visible", g)
    assert s.columns[0].pii_suspect is True
    dumped = s.model_dump_json()
    for raw in ("Bruno", "Smith", "Anna", "Lee"):
        assert raw not in dumped
