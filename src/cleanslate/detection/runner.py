"""Run every detector over a run's input copy and write anomalies.json.

The original file and manifest.json are never touched. The report is written
beside the manifest through a temporary file, so a crash cannot leave a
half-written anomalies.json. Detectors only read; nothing here edits a cell.
"""

import os
from dataclasses import dataclass
from pathlib import Path

from cleanslate.detection.category_variants import detect_category_variants
from cleanslate.detection.date_formats import detect_date_formats
from cleanslate.detection.dates import detect_impossible_date
from cleanslate.detection.duplicates import detect_exact_duplicates
from cleanslate.detection.email_rules import detect_invalid_email
from cleanslate.detection.messy_text import detect_messy_text
from cleanslate.detection.missing import detect_missing
from cleanslate.detection.models import Anomaly, AnomalyReport
from cleanslate.detection.near_duplicates import detect_near_duplicates
from cleanslate.detection.negative import detect_negative
from cleanslate.detection.outliers import detect_outliers
from cleanslate.detection.table import build_table
from cleanslate.errors import CopyChangedError, InvalidRunError
from cleanslate.hashing import sha256_file
from cleanslate.ingest import MANIFEST_FILENAME, read_workbook
from cleanslate.profiling.runner import INPUT_DIRNAME, _load_manifest
from cleanslate.profiling.sheet import profile_sheet

ANOMALIES_FILENAME = "anomalies.json"

DETECTORS = (
    detect_missing,
    detect_invalid_email,
    detect_negative,
    detect_impossible_date,
    detect_outliers,
    detect_exact_duplicates,
    detect_near_duplicates,
    detect_category_variants,
    detect_date_formats,
    detect_messy_text,
)


@dataclass(frozen=True)
class DetectResult:
    """The report and the file it was written to."""

    report: AnomalyReport
    anomalies_path: Path


def _sort_key(a: Anomaly) -> tuple:
    col = -1 if a.grid_col is None else a.grid_col
    return (a.sheet, a.grid_row, col, a.kind.value, a.rule)


def detect_run(run_dir: str | Path) -> DetectResult:
    """Detect anomalies in every sheet of a run's input copy."""
    run_dir = Path(run_dir)
    manifest = _load_manifest(run_dir)
    copy_path = run_dir / INPUT_DIRNAME / Path(manifest.original_filename).name
    if not copy_path.is_file():
        raise InvalidRunError(f"input copy not found: {copy_path}")
    if sha256_file(copy_path) != manifest.copy_sha256:
        raise CopyChangedError(
            f"the input copy no longer matches the hash in {MANIFEST_FILENAME}: "
            f"{copy_path}"
        )

    data = read_workbook(copy_path)
    states = {info.name: info.state for info in data.sheet_infos}
    findings: list[Anomaly] = []
    warnings = list(manifest.warnings)
    for name, grid in data.sheets.items():
        table = build_table(grid, profile_sheet(name, states[name], grid))
        if table is None:
            warnings.append(f"Sheet '{name}' has no data rows; not scanned.")
            continue
        for detector in DETECTORS:
            findings.extend(detector(table))

    report = AnomalyReport(
        run_id=manifest.run_id,
        anomalies=sorted(findings, key=_sort_key),
        warnings=warnings,
    )
    anomalies_path = run_dir / ANOMALIES_FILENAME
    temp_path = run_dir / (ANOMALIES_FILENAME + ".tmp")
    temp_path.write_bytes(report.model_dump_json(indent=2).encode("utf-8") + b"\n")
    os.replace(temp_path, anomalies_path)
    return DetectResult(report=report, anomalies_path=anomalies_path)
