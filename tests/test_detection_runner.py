import pytest
from openpyxl import Workbook

from cleanslate.detection.models import AnomalyReport
from cleanslate.detection.runner import ANOMALIES_FILENAME, detect_run
from cleanslate.errors import CopyChangedError, InvalidRunError
from cleanslate.ingest import ingest


@pytest.fixture
def run_dir(tmp_path):
    wb = Workbook()
    ws = wb.active
    ws.title = "Orders"
    ws.append(["order_id", "email", "quantity"])
    for i in range(30):
        ws.append([f"{i:04d}", f"user{i}@example.com", i + 1])
    ws["B6"] = "bad.example.com"  # grid row 5
    ws["C4"] = -8  # grid row 3
    wb.create_sheet("Notes")  # a sheet with no rows at all
    source = tmp_path / "orders.xlsx"
    wb.save(source)
    return ingest(source, tmp_path / "runs").run_dir


def test_report_is_written_sorted_and_masked(run_dir):
    result = detect_run(run_dir)
    found = [(a.grid_row, a.kind.value) for a in result.report.anomalies]
    assert found == [(3, "negative_value"), (5, "invalid_email")]
    assert result.anomalies_path == run_dir / ANOMALIES_FILENAME
    text = result.anomalies_path.read_text(encoding="utf-8")
    assert AnomalyReport.model_validate_json(text) == result.report
    assert set(result.report.anomalies[1].value) <= set("*.")
    assert "bad" not in text


def test_sheet_without_data_is_reported_as_warning(run_dir):
    report = detect_run(run_dir).report
    assert any("Notes" in w for w in report.warnings)


def test_no_temporary_file_is_left_behind(run_dir):
    detect_run(run_dir)
    assert not (run_dir / (ANOMALIES_FILENAME + ".tmp")).exists()


def test_changed_copy_is_refused(run_dir):
    copy_path = run_dir / "input" / "orders.xlsx"
    with copy_path.open("ab") as handle:
        handle.write(b"x")
    with pytest.raises(CopyChangedError):
        detect_run(run_dir)


def test_missing_run_folder_is_refused(tmp_path):
    with pytest.raises(InvalidRunError):
        detect_run(tmp_path / "does_not_exist")
