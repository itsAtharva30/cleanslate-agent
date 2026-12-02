# Decisions log

| Date | Decision | Why | Alternatives rejected |
|------|----------|-----|-----------------------|
| 2026-11-11 | Repo created on GitHub first, then cloned | GitHub makes the initial commit on main, so pull requests work from the start | git init locally, then add a remote |
| 2026-11-11 | One branch per stage, merged by PR, tagged | Keeps main always working; clean history; mirrors professional workflow | Committing straight to main |
| 2026-11-11 | venv in .venv inside the repo | Built in, teaches what a virtual environment is | conda, uv (uv is in the backlog), poetry |
| 2026-11-11 | pyproject.toml for metadata and dependencies | Modern standard; also holds pytest and ruff settings | requirements.txt only |
| 2026-11-11 | src/ layout with editable install | Prevents tests importing uninstalled code | Flat layout |
| 2026-11-11 | Version defined once in pyproject.toml, read via importlib.metadata | Single source of truth | Hard-coding __version__ in two places |
| 2026-11-11 | ruff for linting and formatting | One fast tool, one config | black + flake8 + isort |
| 2026-11-11 | Add runtime libraries only when a stage needs them | Understand why each dependency exists | Installing the whole stack in Stage 0 |
| 2026-11-11 | data/ ignored by git; synthetic samples live in tests/ | Real datasets may contain PII | Committing sample data in data/ |
| 2026-11-11 | .env.example tracked, .env ignored | API key arrives in Stage 6; secrets must never reach git | Committing a key, or no template |
| 2026-11-13 | Pin pandas below 3 (pandas>=2.3,<3); installed 2.3.3 | pandas 3.1.1's compiled files (ops, internals, index, parsers and others) were blocked by Windows Application Control on this machine; 2.3.3 imports and passes our checks | Disabling the policy (not mine to change); switching to Python 3.12 (would likely hit the same block) |
| 2026-11-13 | Run tools as `python -m pip` / `python -m pytest` / `python -m ruff` | The policy blocked the pip.exe launcher; the module form goes through the allowed python.exe | Fighting the policy |
| 2026-11-11 | Merge stage PRs with "Create a merge commit" and push annotated tags explicitly (git push origin TAG) | Keeps every step commit in main's history; tags are not pushed with branches | Squash or rebase merges; lightweight tags |
| 2026-11-14 | Manifest models forbid unknown fields, use StrictInt for counts and a 64-hex pattern for hashes | The manifest must never hold cell contents; lax mode silently turns "5" into 5 (verified) | Plain dataclasses; Pydantic's default lax ints |
| 2026-11-14 | Manifest timestamps are ISO strings | Predictable JSON on disk, no timezone handling needed | datetime fields |
| 2026-11-14 | sha256_file reads 1 MiB chunks in binary mode and rejects a non-positive chunk size | Big workbooks need not fit in memory; binary mode hashes the exact bytes; chunk size 0 would silently hash nothing | hashlib.file_digest (hides the mechanism); text mode |
| 2026-11-14 | validate_input catches any exception when opening the workbook and raises CorruptWorkbookError from it | The question is only "can this open"; BadZipFile covers non-zip input, and I did not verify what other damage raises | Narrow except BadZipFile |
| 2026-11-14 | create_run: runs_root is required, timestamps have no colons, run folders are never reused, the source is hashed before any folder exists | A relative default moves with the current folder; Windows forbids colons; reuse would destroy evidence; a failed call leaves nothing behind | Default data/runs inside the function; ISO timestamps; mkdir with exist_ok |
| 2026-11-15 | Hazard scan uses a full openpyxl load; pandas supplies values; hidden sheets are read and reported | read_only worksheets have no merged_cells (verified); dropping hidden sheets would lose data silently | read_only mode; skipping hidden sheets |
| 2026-11-15 | ingest re-hashes the original before writing manifest.json; a failed check leaves no manifest and keeps the run folder | A run folder without manifest.json means a failed run, kept for inspection | Writing the manifest first; deleting failed runs (parked) |
| 2026-11-21 | Generated .xlsx bytes are not repeatable, so tests compare cell values; the truth JSON is repeatable; the script is committed and its output git-ignored | openpyxl stamps the save time into file properties and zip entries (verified); committing output would give noisy binary diffs | Comparing workbook hashes; committing the sample .xlsx |
| 2026-11-23 | CLI uses argparse with exit codes 0, 1, 2 and 3; the default runs folder is anchored to the repo; python -m cleanslate is the supported command | No new dependency to verify under the policy; the default must not depend on the current folder; cleanslate.exe is blocked here | click or typer; a relative data/runs |
| 2026-11-25 | Closeout docs are saved after the tag and committed first on the next stage's branch | main stays exactly at the tagged commit | Committing docs to main after tagging |
| 2026-11-25 | The end-of-stage protocol outputs the FULL updated Project instructions, not a patch | The new chat starts from a complete text, so no patch can be applied wrongly or missed | "Replace X with Y" patches |