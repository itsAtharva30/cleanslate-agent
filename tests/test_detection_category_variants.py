import pandas as pd

from cleanslate.detection.category_variants import detect_category_variants
from cleanslate.detection.models import AnomalyKind, Confidence
from cleanslate.detection.table import build_table
from cleanslate.profiling.sheet import profile_sheet

HEADER = ["order_id", "country"]
COUNTRIES = ["Germany", "India", "Japan"]


def body(n):
    return [[f"{i:04d}", COUNTRIES[i % 3]] for i in range(n)]


def make_table(rows):
    grid = pd.DataFrame(rows, dtype=object)
    return build_table(grid, profile_sheet("Orders", "visible", grid))


def test_case_variant_is_reported():
    rows = [HEADER, *body(30)]
    rows[5][1] = "GERMANY"
    found = detect_category_variants(make_table(rows))
    assert len(found) == 1
    a = found[0]
    assert (a.grid_row, a.grid_col, a.column_name) == (5, 1, "country")
    assert a.kind is AnomalyKind.CATEGORY_VARIANT
    assert a.rule == "spelling_variant"
    assert a.value == "GERMANY"
    assert a.confidence is Confidence.HIGH


def test_trailing_space_variant_is_reported():
    rows = [HEADER, *body(30)]
    rows[5][1] = "India "
    found = detect_category_variants(make_table(rows))
    assert [(a.grid_row, a.value) for a in found] == [(5, "India ")]


def test_every_variant_cell_is_reported():
    rows = [HEADER, *body(30)]
    rows[3][1] = "japan"
    rows[6][1] = "JAPAN"
    found = detect_category_variants(make_table(rows))
    assert [a.grid_row for a in found] == [3, 6]


def test_tie_has_low_confidence_and_first_seen_wins():
    rows = [HEADER]
    rows += [[f"{i:04d}", "Germany"] for i in range(10)]
    rows += [[f"{i:04d}", "Japan"] for i in range(10, 20)]
    rows += [[f"{i:04d}", "India"] for i in range(20, 25)]
    rows += [[f"{i:04d}", "india"] for i in range(25, 30)]
    found = detect_category_variants(make_table(rows))
    assert [a.grid_row for a in found] == [26, 27, 28, 29, 30]
    assert {a.confidence for a in found} == {Confidence.LOW}


def test_clean_column_has_no_findings():
    assert detect_category_variants(make_table([HEADER, *body(30)])) == []


def test_free_text_column_is_ignored():
    rows = [["order_id", "customer"], *[[f"{i:04d}", f"Name {i}"] for i in range(30)]]
    rows[6][1] = "NAME 4"
    assert detect_category_variants(make_table(rows)) == []


def test_small_column_is_ignored():
    rows = [HEADER, *body(10)]
    rows[5][1] = "GERMANY"
    assert detect_category_variants(make_table(rows)) == []


def test_blank_cells_are_skipped():
    rows = [HEADER, *body(30)]
    rows[5][1] = None
    rows[6][1] = "   "
    assert detect_category_variants(make_table(rows)) == []


def test_numeric_column_is_ignored():
    rows = [["order_id", "qty"], *[[f"{i:04d}", i % 3] for i in range(30)]]
    assert detect_category_variants(make_table(rows)) == []
