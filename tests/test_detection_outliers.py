import pandas as pd

from cleanslate.detection.models import AnomalyKind, Confidence
from cleanslate.detection.outliers import detect_outliers
from cleanslate.detection.table import build_table
from cleanslate.profiling.sheet import profile_sheet

HEADER = ["order_id", "unit_price"]


def body(n):
    return [[f"{i:04d}", 10 + (i % 20)] for i in range(n)]


def make_table(rows):
    grid = pd.DataFrame(rows, dtype=object)
    return build_table(grid, profile_sheet("Orders", "visible", grid))


def test_high_outlier_is_reported():
    rows = [HEADER, *body(30)]
    rows[5][1] = 5000
    found = detect_outliers(make_table(rows))
    assert len(found) == 1
    a = found[0]
    assert (a.grid_row, a.grid_col, a.column_name) == (5, 1, "unit_price")
    assert a.kind is AnomalyKind.OUTLIER_VALUE
    assert a.rule == "iqr_fence"
    assert a.value == "5000"
    assert a.confidence is Confidence.MEDIUM


def test_low_outlier_is_reported():
    rows = [HEADER, *body(30)]
    rows[5][1] = -500
    found = detect_outliers(make_table(rows))
    assert [(a.grid_row, a.value) for a in found] == [(5, "-500")]


def test_clean_column_has_no_findings():
    assert detect_outliers(make_table([HEADER, *body(30)])) == []


def test_moderate_value_needs_a_lower_k():
    rows = [HEADER, *body(30)]
    rows[5][1] = 40
    assert detect_outliers(make_table(rows)) == []
    found = detect_outliers(make_table(rows), k=1.5)
    assert [a.grid_row for a in found] == [5]


def test_zero_iqr_column_is_skipped():
    rows = [HEADER, *[[f"{i:04d}", 10.0] for i in range(30)]]
    rows[5][1] = 5000
    assert detect_outliers(make_table(rows)) == []


def test_too_few_numbers_is_skipped():
    rows = [HEADER, *body(5)]
    rows[5][1] = 5000
    assert detect_outliers(make_table(rows)) == []


def test_text_column_is_ignored():
    rows = [["order_id", "country"], *[[f"{i:04d}", "Germany"] for i in range(30)]]
    assert detect_outliers(make_table(rows)) == []


def test_mostly_text_column_is_ignored():
    rows = [HEADER, *body(30)]
    for r in range(11, 31):
        rows[r][1] = "n/a"
    rows[5][1] = 5000
    assert detect_outliers(make_table(rows)) == []


def test_blank_and_nan_cells_are_ignored():
    rows = [HEADER, *body(30)]
    rows[5][1] = None
    rows[6][1] = float("nan")
    assert detect_outliers(make_table(rows)) == []


def test_booleans_are_not_numbers():
    rows = [["order_id", "flag"], *[[f"{i:04d}", i % 2 == 0] for i in range(30)]]
    assert detect_outliers(make_table(rows)) == []
