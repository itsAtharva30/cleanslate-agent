import pandas as pd

from cleanslate.detection.models import AnomalyKind, Confidence
from cleanslate.detection.near_duplicates import detect_near_duplicates
from cleanslate.detection.table import build_table
from cleanslate.profiling.sheet import profile_sheet

HEADER = ["order_id", "customer"]


def body(n):
    return [[f"{i:04d}", f"Name {i}"] for i in range(n)]


def make_table(rows):
    grid = pd.DataFrame(rows, dtype=object)
    return build_table(grid, profile_sheet("Orders", "visible", grid))


def near_copy(row):
    return [row[0], row[1].upper() + " "]


def test_case_and_trailing_space_is_reported_on_the_later_row():
    rows = [HEADER, *body(30)]
    rows.append(near_copy(rows[5]))  # grid row 31 resembles grid row 5
    found = detect_near_duplicates(make_table(rows))
    assert len(found) == 1
    a = found[0]
    assert (a.grid_row, a.related_grid_row) == (31, 5)
    assert a.kind is AnomalyKind.NEAR_DUPLICATE
    assert a.rule == "normalized_row_repeat"
    assert a.confidence is Confidence.MEDIUM
    assert a.grid_col is None
    assert a.column_name is None
    assert a.value is None


def test_exact_duplicate_is_not_reported_here():
    rows = [HEADER, *body(30)]
    rows.append(list(rows[5]))
    assert detect_near_duplicates(make_table(rows)) == []


def test_inner_extra_spaces_are_normalized():
    rows = [HEADER, *body(30)]
    rows.append([rows[5][0], "Name   4"])
    found = detect_near_duplicates(make_table(rows))
    assert [(a.grid_row, a.related_grid_row) for a in found] == [(31, 5)]


def test_different_content_is_not_reported():
    rows = [HEADER, *body(30)]
    rows.append([rows[5][0], "Other"])
    assert detect_near_duplicates(make_table(rows)) == []


def test_number_and_text_differ():
    rows = [HEADER, *body(30)]
    rows.append(["x1", 5])
    rows.append(["x1", "5"])
    assert detect_near_duplicates(make_table(rows)) == []


def test_exact_repeat_of_a_near_row_is_left_to_the_exact_detector():
    rows = [HEADER, *body(30)]
    near = near_copy(rows[5])
    rows.append(near)
    rows.append(list(near))
    found = detect_near_duplicates(make_table(rows))
    assert [(a.grid_row, a.related_grid_row) for a in found] == [(31, 5)]


def test_empty_and_whitespace_cells_match_each_other():
    rows = [HEADER, *body(30)]
    rows.append(["0099", None])
    rows.append(["0099", "  "])
    found = detect_near_duplicates(make_table(rows))
    assert [(a.grid_row, a.related_grid_row) for a in found] == [(32, 31)]


def test_blank_rows_are_skipped():
    rows = [HEADER, *body(30)]
    rows.append([None, None])
    rows.append(["  ", None])
    assert detect_near_duplicates(make_table(rows)) == []


def test_clean_table_has_no_findings():
    assert detect_near_duplicates(make_table([HEADER, *body(30)])) == []
