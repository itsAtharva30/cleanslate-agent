import json

import pytest

from cleanslate.detection.evaluate import (
    compare,
    load_found,
    load_truth,
)
from cleanslate.detection.models import (
    Anomaly,
    AnomalyKind,
    AnomalyReport,
    Confidence,
)


def problem(kind, row, column):
    return {"sheet": "Orders", "kind": kind, "row": row, "column": column}


def write_truth(tmp_path, problems):
    path = tmp_path / "truth.json"
    path.write_text(json.dumps({"problems": problems}), encoding="utf-8")
    return path


def test_load_truth_converts_rows_columns_and_kinds(tmp_path):
    path = write_truth(
        tmp_path,
        [
            problem("invalid_email", 8, "C"),
            problem("exact_duplicate", 204, None),
            problem("missing_country", 53, "D"),
            problem("missing_quantity", 60, "F"),
        ],
    )
    assert load_truth(path) == {
        "invalid_email": {("Orders", 7, 2)},
        "exact_duplicate": {("Orders", 203, None)},
        "missing_value": {("Orders", 52, 3), ("Orders", 59, 5)},
    }


def test_unknown_truth_kind_raises(tmp_path):
    path = write_truth(tmp_path, [problem("mystery", 5, "A")])
    with pytest.raises(ValueError, match="mystery"):
        load_truth(path)


def test_perfect_match_scores_one():
    cells = {("Orders", 7, 2), ("Orders", 9, 2)}
    (result,) = compare({"invalid_email": cells}, {"invalid_email": cells})
    assert (result.precision, result.recall) == (1.0, 1.0)
    assert result.missed == []
    assert result.extra == []


def test_missed_and_extra_are_listed():
    truth = {"k": {("Orders", 1, 1), ("Orders", 2, 1)}}
    found = {"k": {("Orders", 2, 1), ("Orders", 3, 1)}}
    (result,) = compare(truth, found)
    assert result.true_positives == 1
    assert result.missed == [("Orders", 1, 1)]
    assert result.extra == [("Orders", 3, 1)]
    assert (result.precision, result.recall) == (0.5, 0.5)


def test_kind_only_in_findings_has_no_recall():
    (result,) = compare({}, {"k": {("Orders", 1, 1)}})
    assert result.n_truth == 0
    assert result.recall is None
    assert result.precision == 0.0


def test_kind_only_in_truth_has_no_precision():
    (result,) = compare({"k": {("Orders", 1, 1)}}, {})
    assert result.n_found == 0
    assert result.precision is None
    assert result.recall == 0.0


def test_results_are_sorted_by_kind():
    cell = {("Orders", 1, 1)}
    results = compare({"b": cell, "a": cell}, {"c": cell})
    assert [r.kind for r in results] == ["a", "b", "c"]


def test_load_found_collapses_findings_to_cells(tmp_path):
    def finding(rule):
        return Anomaly(
            sheet="Orders",
            grid_row=5,
            grid_col=1,
            kind=AnomalyKind.MESSY_TEXT,
            rule=rule,
            reason="test reason",
            confidence=Confidence.HIGH,
        )

    report = AnomalyReport(
        run_id="r1", anomalies=[finding("extra_spaces"), finding("unusual_letter_case")]
    )
    path = tmp_path / "anomalies.json"
    path.write_text(report.model_dump_json(), encoding="utf-8")
    assert load_found(path) == {"messy_text": {("Orders", 5, 1)}}
