import json

import pytest
from pydantic import ValidationError

from cleanslate.detection.models import (
    Anomaly,
    AnomalyKind,
    AnomalyReport,
    Category,
    Color,
    Confidence,
    category_of,
    color_of,
)


def make(**overrides):
    fields = {
        "sheet": "Orders",
        "grid_row": 7,
        "grid_col": 2,
        "column_name": "email",
        "kind": AnomalyKind.INVALID_EMAIL,
        "rule": "email_shape",
        "reason": "does not look like an email address",
        "value": "****.*****5*******.***",
        "confidence": Confidence.HIGH,
    }
    fields.update(overrides)
    return Anomaly(**fields)


def make_duplicate(**overrides):
    fields = {
        "kind": AnomalyKind.EXACT_DUPLICATE,
        "grid_col": None,
        "column_name": None,
        "value": None,
        "rule": "exact_row_repeat",
        "reason": "every field matches an earlier row",
        "grid_row": 203,
        "related_grid_row": 92,
    }
    fields.update(overrides)
    return make(**fields)


def test_every_kind_has_category_and_color():
    for kind in AnomalyKind:
        assert isinstance(category_of(kind), Category)
        assert isinstance(color_of(kind), Color)


@pytest.mark.parametrize(
    ("kind", "color"),
    [
        (AnomalyKind.MISSING_VALUE, Color.BLUE),
        (AnomalyKind.NEGATIVE_VALUE, Color.RED),
        (AnomalyKind.INVALID_EMAIL, Color.RED),
        (AnomalyKind.IMPOSSIBLE_DATE, Color.RED),
        (AnomalyKind.OUTLIER_VALUE, Color.ORANGE),
        (AnomalyKind.EXACT_DUPLICATE, Color.PURPLE),
        (AnomalyKind.NEAR_DUPLICATE, Color.PURPLE),
        (AnomalyKind.CATEGORY_VARIANT, Color.YELLOW),
        (AnomalyKind.DATE_FORMAT, Color.YELLOW),
        (AnomalyKind.MESSY_TEXT, Color.YELLOW),
    ],
)
def test_color_mapping_matches_legend(kind, color):
    assert color_of(kind) is color


def test_valid_finding_builds():
    finding = make()
    assert finding.sheet == "Orders"
    assert finding.grid_col == 2
    assert finding.related_grid_row is None


def test_extra_field_rejected():
    with pytest.raises(ValidationError):
        make(color="red")


def test_negative_position_rejected():
    with pytest.raises(ValidationError):
        make(grid_row=-1)


def test_long_value_rejected():
    with pytest.raises(ValidationError):
        make(value="x" * 101)


def test_bad_rule_id_rejected():
    with pytest.raises(ValidationError):
        make(rule="Bad Rule")


def test_finding_is_frozen():
    finding = make()
    with pytest.raises(ValidationError):
        finding.grid_row = 99


def test_duplicate_requires_related_row():
    with pytest.raises(ValidationError):
        make_duplicate(related_grid_row=None)


def test_non_duplicate_rejects_related_row():
    with pytest.raises(ValidationError):
        make(related_grid_row=3)


def test_related_row_cannot_equal_own_row():
    with pytest.raises(ValidationError):
        make_duplicate(grid_row=50, related_grid_row=50)


def test_row_level_duplicate_has_no_column():
    finding = make_duplicate()
    assert finding.grid_col is None
    assert finding.related_grid_row == 92


def test_report_json_round_trip():
    report = AnomalyReport(run_id="r1", anomalies=[make(), make_duplicate()])
    text = report.model_dump_json()
    assert AnomalyReport.model_validate_json(text) == report
    assert json.loads(text)["anomalies"][0]["kind"] == "invalid_email"


def test_report_defaults():
    report = AnomalyReport(run_id="r1")
    assert report.schema_version == 1
    assert report.anomalies == []
    assert report.warnings == []
