# CleanSlate - Progress
**Current stage:** 1 - Ingest and original protection | **Status:** done
**Last updated:** 2026-11-25

## Completed stages
- Stage 0: Foundation | tag v0.0-stage0 (merge commit 28ee265, PR #1) |
  key files: pyproject.toml, src/cleanslate/__init__.py, tests/test_smoke.py,
  .env.example, .gitignore, README.md, docs/ |
  learned: venv and editable installs, pyproject.toml, src layout, pytest
  basics, ruff lint/format, git ignore rule ordering, secrets hygiene,
  branch / PR / merge / annotated tag workflow
- Stage 1: Ingest and original protection | tag v0.1-stage1 (merge commit
  294b705, PR #2, parents 28ee265 and 56c5c56; 13 step commits preserved:
  fc8b498 d0a0aeb 44dcbc8 2081cc3 42790d7 b831604 8cc8545 c04b559 8d76079
  a3107ae 05ddc34 a679144 56c5c56) | 127 tests, ruff clean |
  key files: src/cleanslate/{errors,models,hashing,runs,ingest,cli,__main__}.py,
  scripts/make_messy_sample.py, tests/ (11 files) |
  what it does: python -m cleanslate ingest <file.xlsx> validates the file,
  hashes the original, copies it into data/runs/<UTC timestamp>_<id>/input/,
  verifies the copy's hash, reads the COPY as raw frames (header=None,
  dtype=object), warns about hidden sheets, merged cells and formulas,
  re-hashes the original, and writes manifest.json (no cell contents).
  Exit codes: 0 ok, 1 unusable input, 2 wrong usage, 3 safety check failed. |
  learned: hashing and why chunking is safe, Pydantic lax vs strict, ordering
  checks so failures leave nothing behind, monkeypatch to prove a safety check
  fails, tmp_path tests, exit codes, argparse subcommands, entry points and
  stale package metadata, experiments before assumptions about libraries,
  why generated .xlsx bytes are not repeatable, ground-truth files, merge
  commit vs squash (prove it with the parent count), annotated tags and the
  ^{} line in git ls-remote

## Current stage checklist
- [x] Stage 1 complete and tagged. Stage 2 (Profiling) not started; its
      overview has NOT been delivered yet.

## Decisions log
See docs/decisions.md for the full log with reasons and rejected alternatives.

## Repo structure (current)
    cleanslate-agent/
    |-- .env.example
    |-- .gitignore
    |-- LICENSE
    |-- README.md
    |-- pyproject.toml           (deps: pandas>=2.3,<3, openpyxl>=3.1, pydantic>=2.9;
    |                             [project.scripts] cleanslate = cleanslate.cli:main)
    |-- data/.gitkeep            (data/* is git-ignored: samples/ and runs/ live here)
    |-- docs/
    |   |-- decisions.md
    |   `-- progress.md
    |-- scripts/
    |   `-- make_messy_sample.py
    |-- src/cleanslate/
    |   |-- __init__.py          (__version__ read from pyproject)
    |   |-- __main__.py          (python -m cleanslate)
    |   |-- cli.py               (argparse, exit codes, DEFAULT_RUNS_ROOT)
    |   |-- errors.py            (CleanSlateError > InputError / IntegrityError family)
    |   |-- hashing.py           (sha256_file)
    |   |-- ingest.py            (validate_input, read_workbook, WorkbookData,
    |   |                         verify_original_untouched, ingest, IngestResult)
    |   |-- models.py            (SheetInfo, RunManifest)
    |   `-- runs.py              (create_run, RunInfo)
    `-- tests/
        |-- test_cli.py, test_entry_point.py, test_errors.py, test_hashing.py
        |-- test_ingest.py, test_models.py, test_pipeline.py
        |-- test_read_workbook.py, test_runs.py, test_sample_generator.py
        `-- test_smoke.py

## Environment and conventions
- Windows PowerShell, venv in .venv, Python 3.14.4, git 2.53.0. Repo is
  nested: E:\Github\Projects\cleanslate-agent\cleanslate-agent (inner folder).
  New files go in the INNER folder; a new terminal opens in the outer folder,
  so cd into the inner one and activate .venv first.
- Application Control blocks pip.exe and cleanslate.exe, and blocked 7 compiled
  files of pandas 3.1.1. Use python -m pip / pytest / ruff / cleanslate.
  Never try to bypass the policy. After installing a package with compiled
  code, run an import check.
- Verified versions: pandas 2.3.3 (pinned <3), openpyxl 3.1.5, pydantic 2.14.3,
  numpy 2.5.4, pytest 9.2.0, ruff 0.17.4. openpyxl sheet states are exactly
  visible, hidden, veryHidden. Pydantic lax mode turns "5" into 5 (StrictInt
  rejects it). read_only openpyxl worksheets have no merged_cells.
- Workflow per step: edit, python -m ruff check . (first), python -m ruff
  format ., python -m pytest, git status, git add <explicit paths>; git commit.
  Confirm new files exist on disk before running pytest. Re-run pytest after
  ruff format.
- Samples: python scripts/make_messy_sample.py writes data/samples/
  messy_orders.xlsx (sheets Orders, Summary, hidden Lookup; Orders has a merged
  title in row 1, the header on row 3, 210 data rows) and messy_orders.truth.json
  (60 planted problems: red 14, orange 4, yellow 22, blue 10, purple 10). Same
  seed gives the same data and a byte-identical truth file, but NOT identical
  .xlsx bytes (save-time stamps), so compare cell values, never workbook hashes.
  Sample SHA-256 from the Stage 1 runs: 54b6461cf341d8f2d786cb104c6938721e48533aaa71ab8c9536d5891ffc5af0
  (it changes if the sample is regenerated).
- Stage closeout docs are saved after the tag and committed as the first
  commit on the next stage's branch.
- PowerShell can show UTF-8 files as garbled text; keep docs ASCII.

## Known issues
- pandas 3.1.1 cannot import here (7 compiled files blocked by the policy).
  pandas is pinned below 3. XlsxWriter and Streamlit are still unverified.
- Formula cells read as empty when the file holds no saved result (files
  written by scripts). Not yet tested with a file saved by Excel.
- The sample's header is on row 3 under a merged title; header detection does
  not exist yet (Stage 2).
- data/runs/ accumulates one folder per run. There is no cleanup.
- Manifest models do not validate values assigned after construction.
- The default runs folder assumes an editable install.
- Repo folder is nested on disk (cleanslate-agent\cleanslate-agent). Cosmetic
  only; left as is to avoid risk.
- The v0.0-stage0 tag was created before that stage's progress update, so the
  tagged progress.md still says "in progress". Harmless.

## Backlog (priority: H/M/L)
- H: Verify XlsxWriter (Stage 5) and Streamlit (Stage 7) install and import on
  Python 3.14.4 under the Application Control policy.
- H: Stage 2 needs header-row detection and type inference on the raw frames.
- M: Test formula-cell reading with a workbook saved by Excel itself.
- M: Real Excel date cells (not text) in the sample generator.
- M: Cleanup or listing of old run folders (failed runs have no manifest.json).
- M: Default runs folder for a non-editable install.
- M: Decide openpyxl vs XlsxWriter at Stage 5 (reading vs styled writing).
- M: GitHub Actions CI running pytest and ruff on every PR.
- M: pre-commit hooks for ruff.
- M: Support .xls, .csv, .ods; detect and reject password-protected files.
- L: validate_assignment=True on the manifest models.
- L: Write the copy to a temporary name and rename it after verification;
  make the run folder read-only after success.
- L: --json output mode and shell completion for the CLI.
- L: Streaming path for very large workbooks; chart-only sheets (untested).
- L: Larger sample for timing tests; patch zip timestamps so sample bytes repeat.
- L: Switch environment tooling to uv.
- L: Stricter ruff rules (docstrings, type annotations) and type checking.
- L: Disable the git pager globally (core.pager) if it keeps getting in the way.

## Next up
- Stage 2: Profiling (branch stage-2-profiling). Step 2.1 commits this
  progress.md and the new decisions.md rows as the first commit on that branch
  (check git status first). Deliver the Stage 2 OVERVIEW first (no code), wait
  for approval, then one step at a time.
- Stage 2 preview: header-row detection (the sample's header is on row 3),
  per-column type inference from the raw object frames, per-column facts
  (missing, distinct, min/max, pattern summaries), output a profile.json with
  Pydantic models holding statistics and masked samples only (never full
  columns), graded against messy_orders.truth.json (for example, exactly 10
  planted blank cells should be counted).

## Handoff for the next chat
- Stage 1 is DONE and tagged (v0.1-stage1 on merge commit 294b705). main is
  at that commit, 127 tests pass, ruff is clean. Stage 2 has not started.
- Before the first Stage 2 step: git status on main should show docs/
  progress.md and docs/decisions.md modified (the closeout docs). Create
  branch stage-2-profiling, then commit exactly those two files.
- Do not repeat the Stage 1 recap. Confirm the state in 2-3 lines, wait for
  "next", then give the Stage 2 overview.