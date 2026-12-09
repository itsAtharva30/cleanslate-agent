import pandas as pd

from cleanslate.detection.duplicates import detect_exact_duplicates
from cleanslate.detection.models import AnomalyKind, Confidence
from cleanslate.detection.table import build_table
from cleanslate.profiling.sheet import profile_sheet

HEADER = ["order_id", "customer"]


def body(n):
    return [[f"{i:04d}", f"Name {i}"] for i in range(n)]


def make_table(rows):
    grid = pd.DataFrame(rows, dtype=object)
    return build_table(grid, profile_sheet("Orders", "visible", grid))


def test_exact_duplicate_is_reported_on_the_later_row():
    rows = [HEADER, *body(30)]
    rows.append(list(rows[5]))  # grid row 31 repeats grid row 5
    found = detect_exact_duplicates(make_table(rows))
    assert len(found) == 1
    a = found[0]
    assert (a.grid_row, a.related_grid_row) == (31, 5)
    assert a.kind is AnomalyKind.EXACT_DUPLICATE
    assert a.rule == "exact_row_repeat"
    assert a.confidence is Confidence.HIGH
    assert a.grid_col is None
    assert a.column_name is None
    assert a.value is None


def test_repeat_points_to_first_occurrence():
    rows = [HEADER, *body(30)]
    rows.append(list(rows[5]))
    rows.append(list(rows[5]))
    found = detect_exact_duplicates(make_table(rows))
    assert [(a.grid_row, a.related_grid_row) for a in found] == [(31, 5), (32, 5)]


def test_near_duplicate_is_not_exact():
    rows = [HEADER, *body(30)]
    rows.append([rows[5][0], rows[5][1].upper() + " "])
    assert detect_exact_duplicates(make_table(rows)) == []


def test_number_and_text_differ():
    rows = [HEADER, *body(30)]
    rows.append(["x1", 5])
    rows.append(["x1", "5"])
    assert detect_exact_duplicates(make_table(rows)) == []


def test_missing_cells_match_each_other():
    rows = [HEADER, *body(30)]
    rows.append(["0099", None])
    rows.append(["0099", float("nan")])
    found = detect_exact_duplicates(make_table(rows))
    assert [(a.grid_row, a.related_grid_row) for a in found] == [(32, 31)]


def test_blank_rows_are_skipped():
    rows = [HEADER, *body(30)]
    rows.append([None, None])
    rows.append(["  ", None])
    assert detect_exact_duplicates(make_table(rows)) == []


def test_clean_table_has_no_findings():
    assert detect_exact_duplicates(make_table([HEADER, *body(30)])) == []
