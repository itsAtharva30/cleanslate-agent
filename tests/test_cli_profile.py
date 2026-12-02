"""Tests for the profile command of the CLI."""

import pytest
from openpyxl import Workbook

from cleanslate.cli import main
from cleanslate.ingest import ingest

ROWS = [
    ["id", "customer", "country", "qty"],
    ["0001", "Bruno Smith", "Brazil", 5],
    ["0002", "Anna Lee", "India", 7],
    ["0002", "Anna Lee", "India", 7],
]


@pytest.fixture
def run(tmp_path):
    source = tmp_path / "orders.xlsx"
    wb = Workbook()
    ws = wb.active
    ws.title = "Orders"
    for r, row in enumerate(ROWS, start=1):
        for c, value in enumerate(row, start=1):
            ws.cell(row=r, column=c, value=value)
    wb.save(source)
    return source, ingest(source, tmp_path / "runs")


def test_profile_command_succeeds(run, capsys):
    _, result = run
    assert main(["profile", str(result.run_dir)]) == 0
    out = capsys.readouterr().out
    assert (result.run_dir / "profile.json").is_file()
    assert "Profile:" in out
    expected = (
        "  - Orders (visible): 3 data rows, 4 columns, "
        "1 duplicate rows, 1 PII-suspect columns"
    )
    assert expected in out
    assert "Warnings:   0" in out


def test_profile_command_prints_no_cell_values(run, capsys):
    _, result = run
    main(["profile", str(result.run_dir)])
    out = capsys.readouterr().out
    for raw in ("Bruno", "Smith", "Anna", "Lee", "Brazil", "India"):
        assert raw not in out


def test_missing_run_folder_exits_1(tmp_path, capsys):
    assert main(["profile", str(tmp_path / "nope")]) == 1
    assert capsys.readouterr().err.startswith("error:")


def test_changed_copy_exits_3(run, capsys):
    source, result = run
    folder = result.run_dir / "input"
    folder.rename(result.run_dir / "input_old")
    folder.mkdir()
    (folder / source.name).write_bytes(b"not the same bytes")
    assert main(["profile", str(result.run_dir)]) == 3
    assert capsys.readouterr().err.startswith("error:")
    assert not (result.run_dir / "profile.json").exists()


def test_missing_argument_is_a_usage_error():
    with pytest.raises(SystemExit) as exc:
        main(["profile"])
    assert exc.value.code == 2


def test_help_lists_the_profile_command(capsys):
    with pytest.raises(SystemExit) as exc:
        main(["--help"])
    assert exc.value.code == 0
    assert "profile" in capsys.readouterr().out
