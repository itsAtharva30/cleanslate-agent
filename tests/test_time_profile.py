"""Keeps scripts/time_profile.py working. It checks behavior, never speed."""

import importlib.util
from pathlib import Path

import pytest

from cleanslate.ingest import ingest
from cleanslate.profiling.runner import profile_run

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "time_profile.py"


@pytest.fixture(scope="module")
def tool():
    spec = importlib.util.spec_from_file_location("time_profile", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_synthetic_workbook_is_ingested_and_profiled(tool, tmp_path):
    source = tmp_path / "t.xlsx"
    tool.build_workbook(source, 20, 1)
    result = ingest(source, tmp_path / "runs")
    orders = profile_run(result.run_dir).profile.sheets[0]
    assert orders.header_row == 2
    assert orders.n_data_rows == 20
    assert orders.duplicate_rows == 0
    assert [c.name for c in orders.columns] == tool.COLUMNS
    assert orders.columns[1].pii_suspect is True
    assert orders.columns[2].pii_suspect is True


def test_main_runs_and_prints_the_phases(tool, capsys):
    assert tool.main(["--rows", "30"]) == 0
    out = capsys.readouterr().out
    assert "ingest (stage 1)" in out
    assert "profile (stage 2)" in out
    assert "data rows 30, duplicate rows 0" in out
