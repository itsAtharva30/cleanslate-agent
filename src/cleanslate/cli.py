"""Command-line interface for CleanSlate.

    python -m cleanslate ingest <file.xlsx> [--runs-dir DIR]
    python -m cleanslate profile <run-folder>
    python -m cleanslate detect <run-folder>

Exit codes:
    0  success
    1  the input file or run folder is unusable
    2  wrong command-line usage (argparse's own convention)
    3  a safety check failed: the original changed or a copy differs
Any other exception is a bug and shows its traceback.
"""

import argparse
import sys
from collections import Counter
from collections.abc import Sequence
from pathlib import Path

from cleanslate import __version__
from cleanslate.detection.runner import detect_run
from cleanslate.errors import CleanSlateError, IntegrityError
from cleanslate.ingest import ingest
from cleanslate.profiling.runner import profile_run

# Anchored to the repo root (src/cleanslate/cli.py -> parents[2]), so the default
# does not depend on the folder you run the command from. This holds for an
# editable install of this repo, which is how the project is developed.
DEFAULT_RUNS_ROOT = Path(__file__).resolve().parents[2] / "data" / "runs"

EXIT_OK = 0
EXIT_ERROR = 1
EXIT_INTEGRITY = 3


def _ingest_command(args: argparse.Namespace) -> int:
    try:
        result = ingest(args.file, args.runs_dir)
    except CleanSlateError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return EXIT_INTEGRITY if isinstance(exc, IntegrityError) else EXIT_ERROR

    manifest = result.manifest
    print(f"Run folder: {result.run_dir.resolve()}")
    print(f"Manifest:   {result.manifest_path.resolve()}")
    print(f"Sheets:     {len(manifest.sheets)}")
    print(f"Original:   unchanged (SHA-256 {manifest.original_sha256_after})")
    print(f"Warnings:   {len(manifest.warnings)}")
    for warning in manifest.warnings:
        print(f"  - {warning}")
    return EXIT_OK


def _profile_command(args: argparse.Namespace) -> int:
    try:
        result = profile_run(args.run_dir)
    except CleanSlateError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return EXIT_INTEGRITY if isinstance(exc, IntegrityError) else EXIT_ERROR

    profile = result.profile
    print(f"Run folder: {args.run_dir.resolve()}")
    print(f"Profile:    {result.profile_path.resolve()}")
    print(f"Sheets:     {len(profile.sheets)}")
    for sheet in profile.sheets:
        suspects = sum(1 for column in sheet.columns if column.pii_suspect)
        duplicates = (
            "not computed" if sheet.duplicate_rows is None else sheet.duplicate_rows
        )
        print(
            f"  - {sheet.name} ({sheet.state}): {sheet.n_data_rows} data rows, "
            f"{sheet.n_cols} columns, {duplicates} duplicate rows, "
            f"{suspects} PII-suspect columns"
        )
        for warning in sheet.warnings:
            print(f"      ! {warning}")
    print(f"Warnings:   {len(profile.warnings)}")
    for warning in profile.warnings:
        print(f"  - {warning}")
    return EXIT_OK


def _detect_command(args: argparse.Namespace) -> int:
    try:
        result = detect_run(args.run_dir)
    except CleanSlateError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return EXIT_INTEGRITY if isinstance(exc, IntegrityError) else EXIT_ERROR

    report = result.report
    counts = Counter(a.kind.value for a in report.anomalies)
    print(f"Run folder: {args.run_dir.resolve()}")
    print(f"Report:     {result.anomalies_path.resolve()}")
    print(f"Findings:   {len(report.anomalies)}")
    for kind in sorted(counts):
        print(f"  - {kind}: {counts[kind]}")
    print(f"Warnings:   {len(report.warnings)}")
    for warning in report.warnings:
        print(f"  - {warning}")
    return EXIT_OK


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="cleanslate",
        description="Turn dirty Excel datasets into clean, color-coded workbooks.",
    )
    parser.add_argument(
        "--version", action="version", version=f"cleanslate {__version__}"
    )
    commands = parser.add_subparsers(dest="command", required=True, metavar="command")

    ingest_parser = commands.add_parser(
        "ingest",
        help="validate a workbook, copy it into a new run folder, record a manifest",
        description=(
            "Validate an .xlsx file, copy it into a new run folder, read the copy "
            "and write manifest.json. The original file is never modified."
        ),
    )
    ingest_parser.add_argument("file", type=Path, help="path to the .xlsx file")
    ingest_parser.add_argument(
        "--runs-dir",
        type=Path,
        default=DEFAULT_RUNS_ROOT,
        help="folder that holds run folders (default: <repo>/data/runs)",
    )
    ingest_parser.set_defaults(handler=_ingest_command)
    profile_parser = commands.add_parser(
        "profile",
        help="profile an ingested run and write profile.json beside the manifest",
        description=(
            "Check that the run's input copy still matches its recorded hash, "
            "profile every sheet and write profile.json into the run folder. "
            "The original file and manifest.json are never modified."
        ),
    )
    profile_parser.add_argument(
        "run_dir", type=Path, help="path to a run folder created by 'ingest'"
    )
    profile_parser.set_defaults(handler=_profile_command)
    detect_parser = commands.add_parser(
        "detect",
        help="find anomalies in an ingested run and write anomalies.json",
        description=(
            "Check that the run's input copy still matches its recorded hash, "
            "run every detector on every sheet and write anomalies.json into "
            "the run folder. Nothing is fixed: detectors only report. The "
            "original file and manifest.json are never modified."
        ),
    )
    detect_parser.add_argument(
        "run_dir", type=Path, help="path to a run folder created by 'ingest'"
    )
    detect_parser.set_defaults(handler=_detect_command)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return args.handler(args)
