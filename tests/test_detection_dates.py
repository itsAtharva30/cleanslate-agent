from datetime import date

import pandas as pd
import pytest

from cleanslate.detection.dates import detect_impossible_date
from cleanslate.detection.models import AnomalyKind, Confidence
from cleanslate.detection.table import build_table
from cleanslate.profiling.sheet import profile_sheet

HEADER = ["order_id", "order_date"]


def body(n):
    return [[f"{i:04d}", "2026-04-08"] for i in range(n)]


def make_table(rows):
    grid = pd.DataFrame(rows, dtype=object)
    return build_table(grid, profile_sheet("Orders", "visible", grid))


def test_valid_dates_pass():
    rows = [HEADER, *body(30)]
    good = ["2024-02-29", "15/06/2026", "05/06/2026", "31.12.2026", "31-12-2026"]
    for offset, text in enumerate(good):
        rows[3 + offset][1] = text
    assert detect_impossible_date(make_table(rows)) == []


@pytest.mark.parametrize(
    "bad",
    ["2026-00-10", "2026-02-30", "2026-07-45", "2026-13-01", "2026-02-29"],
)
def test_impossible_iso_dates_are_reported(bad):
    rows = [HEADER, *body(30)]
    rows[5][1] = bad
    found = detect_impossible_date(make_table(rows))
    assert len(found) == 1
    a = found[0]
    assert (a.grid_row, a.grid_col, a.column_name) == (5, 1, "order_date")
    assert a.kind is AnomalyKind.IMPOSSIBLE_DATE
    assert a.rule == "calendar_date_invalid"
    assert a.value == bad
    assert a.confidence is Confidence.HIGH


@pytest.mark.parametrize(
    "bad", ["31/02/2026", "02/30/2026", "31/04/2026", "00/05/2026"]
)
def test_impossible_slash_dates_are_reported(bad):
    rows = [HEADER, *body(30)]
    rows[5][1] = bad
    found = detect_impossible_date(make_table(rows))
    assert [a.grid_row for a in found] == [5]


def test_non_date_column_is_ignored():
    rows = [["order_id", "country"], *[[f"{i:04d}", "Germany"] for i in range(30)]]
    assert detect_impossible_date(make_table(rows)) == []


def test_mostly_text_column_is_ignored():
    rows = [["order_id", "note"], *[[f"{i:04d}", "see invoice"] for i in range(30)]]
    for r in range(1, 11):
        rows[r][1] = "2026-04-08"
    rows[5][1] = "2026-02-30"
    assert detect_impossible_date(make_table(rows)) == []


def test_unparseable_text_in_date_column_is_not_reported():
    rows = [HEADER, *body(30)]
    rows[5][1] = "TBD"
    assert detect_impossible_date(make_table(rows)) == []


def test_blank_cells_are_skipped():
    rows = [HEADER, *body(30)]
    rows[5][1] = None
    rows[6][1] = "   "
    assert detect_impossible_date(make_table(rows)) == []


def test_real_date_objects_are_fine():
    rows = [HEADER, *body(30)]
    rows[5][1] = date(2026, 4, 8)
    assert detect_impossible_date(make_table(rows)) == []
