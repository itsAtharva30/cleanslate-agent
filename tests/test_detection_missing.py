import pandas as pd

from cleanslate.detection.missing import detect_missing
from cleanslate.detection.models import AnomalyKind, Confidence
from cleanslate.detection.table import build_table
from cleanslate.profiling.sheet import profile_sheet

HEADER = ["order_id", "country", "quantity"]


def filled_rows(n):
    return [[f"{i:04d}", "Germany", i + 1] for i in range(n)]


def make_table(rows):
    grid = pd.DataFrame(rows, dtype=object)
    return build_table(grid, profile_sheet("Orders", "visible", grid))


def test_empty_cell_is_reported():
    rows = [HEADER, *filled_rows(30)]
    rows[5][1] = None  # data row 4 -> grid row 5
    found = detect_missing(make_table(rows))
    assert len(found) == 1
    a = found[0]
    assert (a.grid_row, a.grid_col, a.column_name) == (5, 1, "country")
    assert a.kind is AnomalyKind.MISSING_VALUE
    assert a.rule == "empty_cell"
    assert a.confidence is Confidence.HIGH
    assert a.value is None


def test_nan_cell_is_reported():
    rows = [HEADER, *filled_rows(30)]
    rows[5][1] = float("nan")
    found = detect_missing(make_table(rows))
    assert [(a.grid_row, a.grid_col) for a in found] == [(5, 1)]


def test_whitespace_only_cell_has_its_own_rule():
    rows = [HEADER, *filled_rows(30)]
    rows[5][1] = "   "
    found = detect_missing(make_table(rows))
    assert [a.rule for a in found] == ["whitespace_only_cell"]


def test_lower_fill_gives_medium_confidence():
    rows = [HEADER, *filled_rows(30)]
    for r in (1, 2, 3, 4):
        rows[r][1] = None
    found = detect_missing(make_table(rows))
    assert len(found) == 4
    assert {a.confidence for a in found} == {Confidence.MEDIUM}


def sparse_rows():
    body = [[*row, "note" if i < 5 else None] for i, row in enumerate(filled_rows(20))]
    return [[*HEADER, "notes"], *body]


def test_sparse_column_is_not_flagged():
    assert detect_missing(make_table(sparse_rows())) == []


def test_min_fill_can_be_lowered():
    found = detect_missing(make_table(sparse_rows()), min_fill=0.0)
    assert len(found) == 15


def test_fully_blank_row_is_skipped():
    rows = [HEADER, *filled_rows(30)]
    rows[5] = [None, None, None]
    assert detect_missing(make_table(rows)) == []


def test_clean_table_has_no_findings():
    assert detect_missing(make_table([HEADER, *filled_rows(30)])) == []
