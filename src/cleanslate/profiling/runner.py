"""Profile a whole run: validate it, read the copy, write profile.json.

The original file and manifest.json are never touched. The profile is written
beside the manifest, through a temporary file, so a crash cannot leave a
half-written profile.json.
"""

import os
from dataclasses import dataclass
from pathlib import Path

from cleanslate.errors import CopyChangedError, InvalidRunError
from cleanslate.hashing import sha256_file
from cleanslate.ingest import MANIFEST_FILENAME, read_workbook
from cleanslate.models import RunManifest
from cleanslate.profiling.models import ProfileLimits, WorkbookProfile
from cleanslate.profiling.sheet import profile_sheet

PROFILE_FILENAME = "profile.json"
INPUT_DIRNAME = "input"


@dataclass(frozen=True)
class ProfileResult:
    """The profile and the file it was written to."""

    profile: WorkbookProfile
    profile_path: Path


def _load_manifest(run_dir: Path) -> RunManifest:
    if not run_dir.is_dir():
        raise InvalidRunError(f"run folder not found: {run_dir}")
    manifest_path = run_dir / MANIFEST_FILENAME
    if not manifest_path.is_file():
        raise InvalidRunError(
            f"{MANIFEST_FILENAME} not found in {run_dir}: "
            "a run folder without one is a failed run"
        )
    try:
        text = manifest_path.read_text(encoding="utf-8")
        return RunManifest.model_validate_json(text)
    except ValueError as exc:
        raise InvalidRunError(
            f"{MANIFEST_FILENAME} is not a valid manifest: {exc}"
        ) from exc


def profile_run(
    run_dir: str | Path, limits: ProfileLimits | None = None
) -> ProfileResult:
    """Profile every sheet of a run's input copy and write profile.json."""
    run_dir = Path(run_dir)
    if limits is None:
        limits = ProfileLimits()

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
    sheets = [
        profile_sheet(name, states[name], grid, limits)
        for name, grid in data.sheets.items()
    ]
    profile = WorkbookProfile(
        run_id=manifest.run_id,
        limits=limits,
        sheets=sheets,
        warnings=list(manifest.warnings),
    )

    profile_path = run_dir / PROFILE_FILENAME
    temp_path = run_dir / (PROFILE_FILENAME + ".tmp")
    temp_path.write_bytes(profile.model_dump_json(indent=2).encode("utf-8") + b"\n")
    os.replace(temp_path, profile_path)
    return ProfileResult(profile=profile, profile_path=profile_path)
