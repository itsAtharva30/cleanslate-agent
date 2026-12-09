import pandas as pd

from cleanslate.detection.models import AnomalyKind, Confidence
from cleanslate.detection.negative import detect_negative
from cleanslate.detection.table import build_table
from cleanslate.profiling.sheet import profile_sheet

HEADER = ["order_id", "quantity", "unit_price"]


def body(n):
    return [[f"{i:04d}", i + 1, 10.5] for i in range(n)]


def balance_rows():
    rows = [["order_id", "balance"], *[[f"{i:04d}", i + 1] for i in range(30)]]
    rows[5][1] = -3
    return rows


def make_table(rows):
    grid = pd.DataFrame(rows, dtype=object)
    return build_table(grid, profile_sheet("Orders", "visible", grid))


def test_negative_integer_is_reported():
    rows = [HEADER, *body(30)]
    rows[5][1] = -8
    found = detect_negative(make_table(rows))
    assert len(found) == 1
    a = found[0]
    assert (a.grid_row, a.grid_col, a.column_name) == (5, 1, "quantity")
    assert a.kind is AnomalyKind.NEGATIVE_VALUE
    assert a.rule == "negative_number"
    assert a.value == "-8"
    assert a.confidence is Confidence.HIGH


def test_negative_float_in_price_is_reported():
    rows = [HEADER, *body(30)]
    rows[7][2] = -2.5
    found = detect_negative(make_table(rows))
    assert [(a.grid_row, a.grid_col, a.value) for a in found] == [(7, 2, "-2.5")]


def test_zero_and_positive_are_fine():
    rows = [HEADER, *body(30)]
    rows[3][1] = 0
    assert detect_negative(make_table(rows)) == []


def test_unrelated_column_is_ignored_by_default():
    assert detect_negative(make_table(balance_rows())) == []


def test_custom_hints_can_include_other_columns():
    found = detect_negative(make_table(balance_rows()), name_hints=("balance",))
    assert [(a.grid_row, a.grid_col) for a in found] == [(5, 1)]


def test_number_stored_as_text_is_ignored():
    rows = [HEADER, *body(30)]
    rows[5][1] = "-5"
    assert detect_negative(make_table(rows)) == []


def test_empty_cells_are_ignored():
    rows = [HEADER, *body(30)]
    rows[5][1] = None
    rows[6][1] = float("nan")
    assert detect_negative(make_table(rows)) == []


def test_header_match_is_case_insensitive():
    rows = [["order_id", "Quantity Ordered"], *[[f"{i:04d}", i + 1] for i in range(30)]]
    rows[5][1] = -1
    found = detect_negative(make_table(rows))
    assert [(a.grid_row, a.grid_col) for a in found] == [(5, 1)]
