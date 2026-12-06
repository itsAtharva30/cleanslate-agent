# CleanSlate - Progress
**Current stage:** 3 - Anomaly detection | **Status:** not started (Stage 2 done and tagged)
**Last updated:** 2026-12-05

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
- Stage 2: Profiling | tag v0.2-stage2 (merge commit a369659, PR #3, parents
  294b705 and b78b130; 18 commits preserved: c96e4bb 05da021 553e902 e78add5
  a79bb19 4d18dce 4f2cb94 dd4bc1b 3fd0bd5 97b2cdc 79c2427 ef3a57f 5838173
  ad3039e 4bb99a7 d632081 01e3512 b78b130) | 342 tests, ruff clean |
  key files: src/cleanslate/profiling/{header,models,kinds,stats,summaries,
  textstats,frequent,lookslike,pii,samples,column,sheet,runner}.py, plus
  InvalidRunError and CopyChangedError in errors.py, the profile command in
  cli.py, scripts/time_profile.py, a README Stage 2 section, and tests
  test_profiling_*.py, test_cli_profile.py, test_profile_end_to_end.py,
  test_time_profile.py |
  what it does: python -m cleanslate profile <run-folder> checks the run's
  manifest.json, re-hashes the input copy against it, finds the table in each
  sheet (title and blank rows above the header are skipped, not recorded),
  profiles every column and writes profile.json beside the manifest.
  Per column: counts of each cell kind (integer, floating, boolean, date, text,
  empty, whitespace), distinct count (capped at 1000), numeric and date
  summaries, text length, spacing and case counts, top values and value shapes,
  a looks-like layer (text resembling numbers or dates, with day-first evidence,
  cells stay text), PII-suspect flag with reasons, and deterministic samples.
  Per sheet: header row, data rows, exact duplicate rows. Describes only; it
  judges nothing. For PII-suspect columns only counts and reasons are kept and
  samples are masked. Exit codes: 0 ok, 1 unusable run folder, 2 usage,
  3 the copy no longer matches its hash. |
  learned: per-cell kinds beat column dtypes, storage kind vs looks-like are two
  layers, privacy enforced by the types (caps), determinism via SHA-256 and not
  hash(), single-pass bounded-memory counting, atomic file writes, testing
  against planted ground truth, a timing script instead of a speed test

## Current stage checklist
- [x] Stage 2 complete and tagged (tests green on main, PR #3 merged as a merge
      commit with two parents, tag v0.2-stage2 on a369659 pushed and checked
      with git ls-remote, working tree clean).
- [ ] Stage 3 (Anomaly detection): overview NOT delivered yet.
- [ ] Step 3.1: create branch stage-3-anomaly-detection and commit exactly
      docs/progress.md and docs/decisions.md (check git status first).

## Decisions log
See docs/decisions.md for the full log with reasons and rejected alternatives.
Main Stage 2 decisions: own profiler on pandas and the standard library; kinds
per cell; looks-like kept separate from kinds; header detection is a heuristic;
privacy rule for suspect columns; profile.json beside an untouched manifest;
re-hash the copy before reading it; SHA-256 ranked samples; exact duplicate rows
only; timing as a script, not a speed test.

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
    |   |-- make_messy_sample.py
    |   `-- time_profile.py
    |-- src/cleanslate/
    |   |-- __init__.py          (__version__ read from pyproject)
    |   |-- __main__.py          (python -m cleanslate)
    |   |-- cli.py               (argparse: ingest and profile, exit codes)
    |   |-- errors.py            (CleanSlateError > InputError / IntegrityError family,
    |   |                         InvalidRunError, CopyChangedError)
    |   |-- hashing.py           (sha256_file)
    |   |-- ingest.py            (validate_input, read_workbook, WorkbookData,
    |   |                         verify_original_untouched, ingest, IngestResult,
    |   |                         MANIFEST_FILENAME)
    |   |-- models.py            (SheetInfo, RunManifest)
    |   |-- runs.py              (create_run, RunInfo)
    |   `-- profiling/
    |       |-- __init__.py
    |       |-- header.py        (detect_header, HeaderInfo)
    |       |-- models.py        (WorkbookProfile, SheetProfile, ColumnProfile,
    |       |                     ProfileLimits, KindCounts, caps)
    |       |-- kinds.py         (Kind, classify_value, count_kinds)
    |       |-- stats.py         (column_counts)
    |       |-- summaries.py     (numeric_summary, date_summary)
    |       |-- textstats.py     (text_summary)
    |       |-- frequent.py      (top_values, top_shapes, value_shape)
    |       |-- lookslike.py     (looks_like)
    |       |-- pii.py           (detect_pii, header_hints, mask_value)
    |       |-- samples.py       (sample_values)
    |       |-- column.py        (profile_column, column_name)
    |       |-- sheet.py         (profile_sheet, count_duplicate_rows)
    |       `-- runner.py        (profile_run, ProfileResult, PROFILE_FILENAME)
    `-- tests/
        |-- Stage 0-1: test_cli, test_entry_point, test_errors, test_hashing,
        |   test_ingest, test_models, test_pipeline, test_read_workbook, test_runs,
        |   test_sample_generator, test_smoke
        `-- Stage 2: test_profiling_{header,models,kinds,stats,summaries,textstats,
            frequent,lookslike,pii,samples,column,sheet,runner}, test_cli_profile,
            test_profile_end_to_end, test_time_profile

## Environment and conventions
- Windows PowerShell, venv in .venv, Python 3.14.4, git 2.53.0. Repo is
  nested: E:\Github\Projects\cleanslate-agent\cleanslate-agent (inner folder).
  New files go in the INNER folder; a new terminal opens in the outer folder,
  so cd into the inner one and activate .venv first.
- Application Control blocks pip.exe and cleanslate.exe, and blocked 7 compiled
  files of pandas 3.1.1. Use python -m pip / pytest / ruff / cleanslate.
  Never try to bypass the policy. After installing a package with compiled
  code, run an import check. Stage 2 added no dependency.
- Verified versions: pandas 2.3.3 (pinned <3), openpyxl 3.1.5, pydantic 2.14.3,
  numpy 2.5.4, pytest 9.2.0, ruff 0.17.4. openpyxl sheet states are exactly
  visible, hidden, veryHidden. Pydantic lax mode turns "5" into 5 (StrictInt
  rejects it). read_only openpyxl worksheets have no merged_cells.
- Gate order before every commit: python -m ruff check . ; python -m ruff
  format . ; python -m ruff check . again ; python -m pytest -q ; git status ;
  then git add <explicit paths>; git commit. Confirm new files exist on disk
  (Get-ChildItem) and check file names before running pytest.
- Never paste a URL into PowerShell; use a browser or Start-Process "url".
  Use real names in commands, never <placeholders>.
- Merge by PR with "Create a merge commit"; prove two parents with git log -1
  --pretty=%P; pull main; annotated tag on the merge commit; git push origin
  <tag>; verify with git ls-remote --tags origin.
- Samples: python scripts/make_messy_sample.py writes data/samples/
  messy_orders.xlsx (sheets Orders, Summary, hidden Lookup; Orders has a merged
  title in row 1, the header on row 3, 210 data rows) and messy_orders.truth.json
  (60 planted problems: red 14, orange 4, yellow 22, blue 10, purple 10; kinds:
  missing_country 5, missing_quantity 5, price_outlier 4, exact_duplicate 6,
  near_duplicate 4, impossible_date 4, invalid_email 5, negative_quantity 5,
  country_variant 8, date_format 6, messy_name 8). Truth rows are Excel 1-based
  (header_row 3, first_data_row 4); the profile uses 0-based grid positions (2
  and 3). Same seed gives the same data and a byte-identical truth file, but NOT
  identical .xlsx bytes (save-time stamps), so compare cell values, never
  workbook hashes. Sample SHA-256 from the Stage 1 runs: 54b6461cf341d8f2d786cb10
  4c6938721e48533aaa71ab8c9536d5891ffc5af0 (it changes if the sample is
  regenerated; written here on two lines).
- A profiled run exists locally at data/runs/20261123T111305Z_4db1cd
  (git-ignored, may be deleted; three run folders exist from Stage 1 work).
- Stage closeout docs are saved after the tag and committed as the first
  commit on the next stage's branch.
- PowerShell can show UTF-8 files as garbled text; keep docs ASCII.

## Known issues
- pandas 3.1.1 cannot import here (7 compiled files blocked by the policy).
  pandas is pinned below 3. XlsxWriter and Streamlit are still unverified.
- Formula cells read as empty when the file holds no saved result (files
  written by scripts). Not yet tested with a file saved by Excel.
- Header detection is a heuristic with no user override.
- PII detection is a heuristic: it misses names under neutral headers and phone
  numbers stored as numbers. profile.json holds short real values (up to 10 top
  values and 5 samples, 100 characters each) for columns that are not flagged.
- The sample has no real Excel date cells (all dates are text), so date_summary
  is only covered by unit tests.
- Ingest loads the whole workbook for the hazard scan. At 50,000 rows on this
  machine, ingest took 14.9 s and profile 18.4 s; 5x the rows cost about 7x
  the time. Memory was not measured.
- The profile cannot see: impossible dates, near-duplicates, how many cells are
  outliers or negatives, which messy names are defects. These are Stage 3.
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
- H (Stage 6): re-check every LLM payload for PII at the boundary; consider a
  stricter mask (the current mask keeps spaces and punctuation).
- M-H (Stage 9): classify each cell once and share the result between the
  profiling building blocks (each cell is classified about 8 times now).
- M (Stage 9): investigate the super-linear scaling and measure memory.
- M: let the user override the header row.
- M: PII detection for numbers stored as numbers (phones, Aadhaar-style IDs) and
  Luhn checks for card numbers.
- M: more number formats in the looks-like layer (currency, scientific, 1.234,56).
- M: Real Excel date cells (not text) in the sample generator.
- M: Test formula-cell reading with a workbook saved by Excel itself.
- M: Cleanup or listing of old run folders (failed runs have no manifest.json).
- M: Default runs folder for a non-editable install.
- M: Decide openpyxl vs XlsxWriter at Stage 5 (reading vs styled writing).
- M: GitHub Actions CI running pytest and ruff on every PR.
- M: pre-commit hooks for ruff.
- M: Support .xls, .csv, .ods; detect and reject password-protected files.
- L: month-name and two-digit-year dates; an "other" cell kind; count non-finite
  numbers; whitespace variants other than spaces.
- L: record the title text above a header; count blank and trailing rows as a fact.
- L: one command that runs ingest and profile; CLI flags for the profile limits.
- L: re-hash the copy after reading it; check the run folder name equals run_id.
- L: constant-memory quantiles; bottom-k samples and top-k counts for capped columns.
- L: keep coarse summaries for flagged numeric columns; PII hint list from YAML.
- L: value-based name detection (NER).
- L: validate_assignment=True on the manifest models.
- L: Write the copy to a temporary name and rename it after verification;
  make the run folder read-only after success.
- L: --json output mode and shell completion for the CLI.
- L: Streaming path for very large workbooks; chart-only sheets (untested).
- L: Patch zip timestamps so sample bytes repeat.
- L: Switch environment tooling to uv.
- L: Stricter ruff rules (docstrings, type annotations) and type checking.
- L: Disable the git pager globally (core.pager) if it keeps getting in the way.

## Next up
- Stage 3: Anomaly detection (branch stage-3-anomaly-detection). Step 3.1
  commits this progress.md and the new decisions.md rows as the first commit on
  that branch (check git status first). Deliver the Stage 3 OVERVIEW first (no
  code), wait for approval, then one step at a time.
- Stage 3 preview: detect anomalies cell by cell and row by row from the copy
  plus the profile; output structured records (sheet, row, column, kind, color
  category, evidence); no data changes. Targets from the truth file: red (invalid
  emails, negative quantities, impossible dates), orange (price outliers), yellow
  (country variants, date formats, messy names), blue (missing values), purple
  (exact and near duplicates). Rules and thresholds in YAML config; outlier
  method to decide (IQR, z-score or MAD). Graded against messy_orders.truth.json
  with precision and recall per kind. Open questions: the definition of a
  near-duplicate, day-first vs month-first for the slash dates, and how anomaly
  records treat values from PII-suspect columns.

## Handoff for the next chat
- Stages 0, 1 and 2 are DONE and tagged (v0.0-stage0, v0.1-stage1,
  v0.2-stage2). Stage 2 was merged by PR #3 as merge commit a369659 (parents
  294b705 and b78b130); the annotated tag v0.2-stage2 is on a369659, pushed and
  checked with git ls-remote. main is at a369659, 342 tests pass, ruff is clean.
- Before the first Stage 3 step: git status on main should show docs/
  progress.md and docs/decisions.md modified (the closeout docs). Create branch
  stage-3-anomaly-detection, then commit exactly those two files.
- Do not repeat the Stage 2 recap or the Stage 3 preview above as an overview.
  Confirm the state in 2-3 lines, wait for "next", then give the Stage 3
  overview (no code), and wait for approval before Step 3.1.