from datetime import date

import pandas as pd

from cleanslate.detection.date_formats import detect_date_formats
from cleanslate.detection.models import AnomalyKind, Confidence
from cleanslate.detection.table import build_table
from cleanslate.profiling.sheet import profile_sheet

HEADER = ["order_id", "order_date"]


def body(n):
    return [[f"{i:04d}", "2026-04-08"] for i in range(n)]


def make_table(rows):
    grid = pd.DataFrame(rows, dtype=object)
    return build_table(grid, profile_sheet("Orders", "visible", grid))


def test_minority_format_is_reported():
    rows = [HEADER, *body(30)]
    rows[5][1] = "15/06/2026"
    found = detect_date_formats(make_table(rows))
    assert len(found) == 1
    a = found[0]
    assert (a.grid_row, a.grid_col, a.column_name) == (5, 1, "order_date")
    assert a.kind is AnomalyKind.DATE_FORMAT
    assert a.rule == "minority_date_format"
    assert a.value == "15/06/2026"
    assert a.confidence is Confidence.HIGH


def test_larger_minority_gives_medium_confidence():
    rows = [HEADER, *body(30)]
    for r in range(1, 8):
        rows[r][1] = "15/06/2026"
    found = detect_date_formats(make_table(rows))
    assert len(found) == 7
    assert {a.confidence for a in found} == {Confidence.MEDIUM}


def test_no_clear_majority_reports_nothing():
    rows = [HEADER, *body(30)]
    for r in range(16, 31):
        rows[r][1] = "15/06/2026"
    assert detect_date_formats(make_table(rows)) == []


def test_consistent_column_has_no_findings():
    assert detect_date_formats(make_table([HEADER, *body(30)])) == []


def test_non_date_column_is_ignored():
    rows = [["order_id", "country"], *[[f"{i:04d}", "Germany"] for i in range(30)]]
    assert detect_date_formats(make_table(rows)) == []


def test_impossible_iso_date_is_not_a_format_problem():
    rows = [HEADER, *body(30)]
    rows[5][1] = "2026-02-30"
    assert detect_date_formats(make_table(rows)) == []


def test_blank_cells_are_skipped():
    rows = [HEADER, *body(30)]
    rows[5][1] = None
    rows[6][1] = "   "
    assert detect_date_formats(make_table(rows)) == []


def test_real_date_object_in_text_column_is_reported():
    rows = [HEADER, *body(30)]
    rows[5][1] = date(2026, 4, 8)
    found = detect_date_formats(make_table(rows))
    assert [(a.grid_row, a.value) for a in found] == [(5, "2026-04-08")]
