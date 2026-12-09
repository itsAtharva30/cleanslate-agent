import pandas as pd
import pytest

from cleanslate.detection.email_rules import detect_invalid_email
from cleanslate.detection.models import AnomalyKind, Confidence
from cleanslate.detection.table import build_table
from cleanslate.profiling.sheet import profile_sheet

HEADER = ["order_id", "email", "quantity"]


def body(n):
    return [[f"{i:04d}", f"user{i}@example.com", i + 1] for i in range(n)]


def make_table(rows):
    grid = pd.DataFrame(rows, dtype=object)
    return build_table(grid, profile_sheet("Orders", "visible", grid))


def test_valid_emails_pass():
    rows = [HEADER, *body(30)]
    rows[3][1] = "first.last+tag@mail.example.co.in"
    assert detect_invalid_email(make_table(rows)) == []


def test_missing_at_is_reported_and_masked():
    rows = [HEADER, *body(30)]
    rows[5][1] = "farid.rossi5example.com"
    found = detect_invalid_email(make_table(rows))
    assert len(found) == 1
    a = found[0]
    assert (a.grid_row, a.grid_col, a.column_name) == (5, 1, "email")
    assert a.kind is AnomalyKind.INVALID_EMAIL
    assert a.rule == "email_shape"
    assert a.confidence is Confidence.HIGH
    assert set(a.value) <= set("*.")


@pytest.mark.parametrize(
    "bad",
    ["a@b", "@b.com", "a@@b.com", "a b@c.com", "a@b..com", "a@.com", "a@b."],
)
def test_bad_shapes_are_reported(bad):
    rows = [HEADER, *body(30)]
    rows[5][1] = bad
    found = detect_invalid_email(make_table(rows))
    assert [a.grid_row for a in found] == [5]


def test_non_email_column_is_ignored():
    rows = [["order_id", "country"], *[[f"{i:04d}", "Germany"] for i in range(30)]]
    assert detect_invalid_email(make_table(rows)) == []


def test_email_column_found_by_content():
    rows = [["order_id", "contact"], *body(10)]
    rows = [rows[0], *[[r[0], r[1]] for r in rows[1:]]]
    rows[3][1] = "nope"
    found = detect_invalid_email(make_table(rows))
    assert [(a.grid_row, a.value) for a in found] == [(3, "****")]


def test_blank_cells_are_skipped():
    rows = [HEADER, *body(30)]
    rows[5][1] = None
    rows[6][1] = "   "
    assert detect_invalid_email(make_table(rows)) == []


def test_non_text_value_is_reported():
    rows = [HEADER, *body(30)]
    rows[5][1] = 12345
    found = detect_invalid_email(make_table(rows))
    assert [(a.grid_row, a.value) for a in found] == [(5, "*****")]


def test_padded_email_is_ok():
    rows = [HEADER, *body(30)]
    rows[5][1] = "  a@b.com "
    assert detect_invalid_email(make_table(rows)) == []
