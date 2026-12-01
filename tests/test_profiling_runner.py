"""Tests for profiling a whole run."""

import pytest
from openpyxl import Workbook

from cleanslate.errors import (
    CleanSlateError,
    CopyChangedError,
    IntegrityError,
    InvalidRunError,
)
from cleanslate.hashing import sha256_file
from cleanslate.ingest import ingest
from cleanslate.profiling.models import ProfileLimits, WorkbookProfile
from cleanslate.profiling.runner import PROFILE_FILENAME, profile_run

ORDERS = [
    ["Q4 Orders Export"],
    [],
    ["order_id", "customer", "country", "quantity"],
    ["0001", "Bruno Smith", "Brazil", 5],
    ["0002", "Anna Lee", "India", 7],
    ["0002", "Anna Lee", "India", 7],
]
LOOKUP = [["country", "code"], ["India", "IN"]]


def fill(ws, rows):
    for r, row in enumerate(rows, start=1):
        for c, value in enumerate(row, start=1):
            ws.cell(row=r, column=c, value=value)


@pytest.fixture
def run(tmp_path):
    source = tmp_path / "messy.xlsx"
    wb = Workbook()
    orders = wb.active
    orders.title = "Orders"
    fill(orders, ORDERS)
    orders.merge_cells("A1:D1")
    lookup = wb.create_sheet("Lookup")
    fill(lookup, LOOKUP)
    lookup.sheet_state = "hidden"
    wb.save(source)
    return source, ingest(source, tmp_path / "runs")


def test_profiles_every_sheet(run):
    _, result = run
    out = profile_run(result.run_dir)
    profile = out.profile
    assert profile.run_id == result.manifest.run_id
    assert [s.name for s in profile.sheets] == ["Orders", "Lookup"]
    orders, lookup = profile.sheets
    assert orders.state == "visible"
    assert (orders.header_row, orders.first_data_row) == (2, 3)
    assert (orders.n_data_rows, orders.n_cols) == (3, 4)
    assert orders.duplicate_rows == 1
    assert lookup.state == "hidden"
    assert lookup.n_data_rows == 1
    assert out.profile_path == result.run_dir / PROFILE_FILENAME


def test_profile_file_round_trips(run):
    _, result = run
    out = profile_run(result.run_dir)
    text = out.profile_path.read_text(encoding="utf-8")
    assert WorkbookProfile.model_validate_json(text) == out.profile


def test_hazard_warnings_are_copied_from_the_manifest(run):
    _, result = run
    out = profile_run(result.run_dir)
    assert out.profile.warnings == result.manifest.warnings
    assert out.profile.warnings


def test_original_manifest_and_copy_are_untouched(run):
    source, result = run
    copy = result.run_dir / "input" / source.name

    def snapshot():
        return (
            sha256_file(source),
            result.manifest_path.read_bytes(),
            sha256_file(copy),
        )

    before = snapshot()
    profile_run(result.run_dir)
    assert snapshot() == before


def test_profile_json_is_repeatable(run):
    _, result = run
    first = profile_run(result.run_dir).profile_path.read_bytes()
    second = profile_run(result.run_dir).profile_path.read_bytes()
    assert first == second


def test_no_temp_file_is_left_behind(run):
    _, result = run
    profile_run(result.run_dir)
    names = sorted(p.name for p in result.run_dir.iterdir())
    assert names == ["input", "manifest.json", "profile.json"]


def test_profile_file_has_no_suspect_values_or_titles(run):
    _, result = run
    text = profile_run(result.run_dir).profile_path.read_text(encoding="utf-8")
    for raw in ("Bruno", "Smith", "Anna", "Lee", "Q4 Orders"):
        assert raw not in text


def test_limits_are_recorded_and_used(run):
    _, result = run
    limits = ProfileLimits(max_top_values=2, max_samples=1)
    profile = profile_run(result.run_dir, limits).profile
    assert profile.limits == limits
    country = profile.sheets[0].columns[2]
    assert len(country.top_values) == 2
    assert len(country.samples) == 1


def test_missing_run_folder(tmp_path):
    with pytest.raises(InvalidRunError):
        profile_run(tmp_path / "nope")


def test_missing_manifest(run):
    _, result = run
    result.manifest_path.unlink()
    with pytest.raises(InvalidRunError):
        profile_run(result.run_dir)


@pytest.mark.parametrize("content", ["not json", "{}"])
def test_invalid_manifest(run, content):
    _, result = run
    result.manifest_path.write_text(content, encoding="utf-8")
    with pytest.raises(InvalidRunError):
        profile_run(result.run_dir)


def test_missing_copy(run):
    _, result = run
    (result.run_dir / "input").rename(result.run_dir / "input_moved")
    with pytest.raises(InvalidRunError):
        profile_run(result.run_dir)


def test_changed_copy_is_an_integrity_error(run):
    source, result = run
    folder = result.run_dir / "input"
    folder.rename(result.run_dir / "input_old")
    folder.mkdir()
    (folder / source.name).write_bytes(b"not the same bytes")
    with pytest.raises(CopyChangedError):
        profile_run(result.run_dir)
    assert not (result.run_dir / PROFILE_FILENAME).exists()


def test_error_classes():
    assert issubclass(CopyChangedError, IntegrityError)
    assert issubclass(InvalidRunError, CleanSlateError)
    assert not issubclass(InvalidRunError, IntegrityError)
