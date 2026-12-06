import pandas as pd
import pytest

from cleanslate.detection.table import build_table, excel_ref, safe_value
from cleanslate.profiling.models import SheetProfile
from cleanslate.profiling.sheet import profile_sheet


def make_grid():
    rows = [
        ["Q4 Orders", None, None],
        [None, None, None],
        ["order_id", "email", "quantity"],
        ["0001", "a@example.com", 5],
        ["0002", "b@example.com", 7],
    ]
    return pd.DataFrame(rows, dtype=object)


@pytest.mark.parametrize(
    ("row", "col", "expected"),
    [(0, 0, "A1"), (13, 2, "C14"), (0, 26, "AA1"), (203, None, "204")],
)
def test_excel_ref(row, col, expected):
    assert excel_ref(row, col) == expected


@pytest.mark.parametrize(
    ("value", "pii", "expected"),
    [
        (None, False, None),
        (float("nan"), False, None),
        ("abc", False, "abc"),
        ("a.b 1", True, "*.* *"),
        (5, False, "5"),
    ],
)
def test_safe_value(value, pii, expected):
    assert safe_value(value, pii) == expected


def test_safe_value_caps_length():
    assert len(safe_value("x" * 500, False)) == 100


def test_build_table_slices_data_rows():
    grid = make_grid()
    table = build_table(grid, profile_sheet("Orders", "visible", grid))
    assert table.sheet == "Orders"
    assert table.first_data_row == 3
    assert table.n_rows == 2
    assert table.grid_row(1) == 4
    assert table.columns[2].values == (5, 7)


def test_build_table_columns_carry_names_and_pii():
    grid = make_grid()
    table = build_table(grid, profile_sheet("Orders", "visible", grid))
    assert [c.name for c in table.columns] == ["order_id", "email", "quantity"]
    assert [c.pii for c in table.columns] == [False, True, False]


def test_build_table_without_data_returns_none():
    grid = pd.DataFrame([["a", "b"]], dtype=object)
    profile = SheetProfile(name="S", state="visible", n_data_rows=0, n_cols=2)
    assert build_table(grid, profile) is None


def test_build_table_rejects_shape_mismatch():
    grid = pd.DataFrame([["a", "b"], [1, 2]], dtype=object)
    profile = SheetProfile(
        name="S", state="visible", n_data_rows=1, n_cols=5, first_data_row=1
    )
    with pytest.raises(ValueError, match="columns"):
        build_table(grid, profile)
