import pandas as pd

from cleanslate.detection.messy_text import detect_messy_text
from cleanslate.detection.models import AnomalyKind, Confidence
from cleanslate.detection.table import build_table
from cleanslate.profiling.sheet import profile_sheet

HEADER = ["order_id", "customer"]
COUNTRIES = ["Germany", "India", "Japan"]


def body(n):
    return [[f"{i:04d}", f"Name {i}"] for i in range(n)]


def make_table(rows):
    grid = pd.DataFrame(rows, dtype=object)
    return build_table(grid, profile_sheet("Orders", "visible", grid))


def test_edge_space_is_reported():
    rows = [HEADER, *body(30)]
    rows[5][1] = "Name 99 "
    found = detect_messy_text(make_table(rows))
    assert len(found) == 1
    a = found[0]
    assert (a.grid_row, a.grid_col, a.column_name) == (5, 1, "customer")
    assert a.kind is AnomalyKind.MESSY_TEXT
    assert a.rule == "extra_spaces"
    assert a.confidence is Confidence.HIGH


def test_repeated_inner_space_is_reported():
    rows = [HEADER, *body(30)]
    rows[5][1] = "Name  99"
    found = detect_messy_text(make_table(rows))
    assert [a.rule for a in found] == ["extra_spaces"]


def test_case_only_problem_is_reported():
    rows = [HEADER, *body(30)]
    rows[5][1] = "name 99"
    found = detect_messy_text(make_table(rows))
    assert [(a.grid_row, a.rule) for a in found] == [(5, "unusual_letter_case")]
    assert found[0].confidence is Confidence.MEDIUM


def test_spaces_and_case_give_two_findings_for_one_cell():
    rows = [HEADER, *body(30)]
    rows[5][1] = "  NAME   99 "
    found = detect_messy_text(make_table(rows))
    assert {a.rule for a in found} == {"extra_spaces", "unusual_letter_case"}
    assert {(a.grid_row, a.grid_col) for a in found} == {(5, 1)}


def test_category_column_is_left_to_the_variant_detector():
    rows = [
        ["order_id", "country"],
        *[[f"{i:04d}", COUNTRIES[i % 3]] for i in range(30)],
    ]
    rows[5][1] = "GERMANY "
    assert detect_messy_text(make_table(rows)) == []


def test_no_dominant_case_reports_no_case_findings():
    rows = [HEADER, *body(30)]
    for r in range(16, 31):
        rows[r][1] = f"NAME {r}"
    assert detect_messy_text(make_table(rows)) == []


def test_small_column_skips_the_case_rule():
    rows = [HEADER, *body(10)]
    rows[5][1] = "name 99"
    assert detect_messy_text(make_table(rows)) == []


def test_blank_cells_are_skipped():
    rows = [HEADER, *body(30)]
    rows[5][1] = None
    rows[6][1] = "   "
    assert detect_messy_text(make_table(rows)) == []


def test_clean_table_has_no_findings():
    assert detect_messy_text(make_table([HEADER, *body(30)])) == []


def test_edge_space_in_an_id_column_is_reported():
    rows = [["order_id", "qty"], *[[f"{i:04d}", i] for i in range(30)]]
    rows[5][0] = "0004 "
    found = detect_messy_text(make_table(rows))
    assert [(a.grid_row, a.rule) for a in found] == [(5, "extra_spaces")]
