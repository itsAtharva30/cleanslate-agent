# CleanSlate

An agent that turns dirty Excel datasets into clean, color-coded, print-ready
workbooks, with a full change log and insights.

> **Status:** early development. Stages 0 to 3 (foundation, ingest and
> original protection, profiling, anomaly detection) are done. Cleaning is not
> built yet. See [docs/progress.md](docs/progress.md).

## Planned workflow

Upload a messy `.xlsx` file, then detect anomalies, propose fixes, apply them
to a **copy**, and receive a clean workbook containing: a cover sheet, the
original data, the cleaned data (color-coded), an anomaly report, a change log,
and insights.

## Design principles

- The original file is never modified. All work happens on a copy in a
  per-run folder, verified with a SHA-256 hash.
- The LLM decides and explains. Plain Python code touches the data. The LLM
  returns structured JSON, never edits cells directly.
- Every change is logged (cell, column, before, after, rule, reason).
- Humans approve fixes before they are applied.
- Full datasets are never sent to an LLM. Only profiles and small samples are
  sent, with PII masked.

## Color legend

| Color  | Meaning                                    |
|--------|--------------------------------------------|
| Red    | Invalid or impossible value, left unfixed  |
| Orange | Outlier, kept                              |
| Yellow | Auto-corrected (format, case, spacing)     |
| Blue   | Imputed value                              |
| Purple | Duplicate removed or merged                |
| None   | Clean                                      |

## Setup (Windows PowerShell)

```powershell
git clone https://github.com/itsAtharva30/cleanslate-agent.git
cd cleanslate-agent
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"
```

## Using it (Stage 1: ingest)

Stage 1 validates a workbook, copies it into a new run folder, verifies the
copy, reads the copy and records a manifest. It does not clean anything yet.

```powershell
python -m cleanslate ingest path\to\file.xlsx
```

Each run creates `data\runs\<UTC timestamp>_<id>\` containing
`input\<your file>` (the verified copy) and `manifest.json`. Use `--runs-dir`
to choose another folder. The original file is never modified: it is hashed
before the copy and again at the end, and the run fails if the hash changed.

The manifest records names, SHA-256 hashes, counts, library versions and
warnings (hidden sheets, merged cells, formulas). It never contains cell
contents.

Exit codes: `0` success, `1` unusable input file, `2` wrong usage, `3` a safety
check failed (the original changed or the copy differs).

The package also declares a `cleanslate` console command. Some Windows setups
block the launcher it generates (Application Control), so `python -m
cleanslate` is the form that always works.

## Using it (Stage 2: profile)

Stage 2 describes the data in an ingested run. It does not change or clean
anything.

```powershell
python -m cleanslate profile data\runs\<run folder>
```

Use a folder created by `ingest`. The command checks that the run has a valid
`manifest.json` and that the copy in `input\` still matches the hash recorded
there, finds the table in each sheet (title rows above the header are skipped),
profiles every column and writes `profile.json` beside the manifest. The
original file and `manifest.json` are never touched, and running it again
gives identical bytes.

Per column, the profile records: how many cells of each kind (integer,
floating, boolean, date, text, empty, whitespace), the distinct count, numeric
and date summaries, text length, spacing and case counts, the most frequent
values and value shapes, whether text looks like numbers or dates (the cells
stay text), and a few sample values. Per sheet it records the header row, the
data rows and the exact duplicate rows. It only describes: deciding what is
wrong is Stage 3.

Privacy: columns that look like personal data (a header such as name or email,
or email-shaped or phone-shaped values) are flagged. For a flagged column the
profile keeps counts and the reasons only: no frequent values, no shapes, no
numeric or date summaries, and the samples are masked (every letter and digit
becomes `*`). This detector is a heuristic, not a guarantee. For columns that
are not flagged, `profile.json` does contain short real values (up to 10
frequent values and 5 samples, each clipped to 100 characters), so treat the
file like your data and do not share it blindly. The terminal summary prints
counts and names only.

Exit codes: `0` success, `1` unusable run folder (missing, no valid manifest,
or no input copy), `2` wrong usage, `3` the input copy no longer matches its
recorded hash.

Limits: at most 1000 distinct values are tracked per column (a column that
reaches this is marked as capped), and the duplicate-row count is skipped above
200,000 data rows. To time the pipeline on a large synthetic workbook, run
`python scripts/time_profile.py`. On the author's machine, one run with 50,000
rows took about 15 s to ingest and 18 s to profile.

## Using it (Stage 3: detect)

Stage 3 finds what looks wrong in an ingested run. It only reports: it never
changes or fixes a cell. Fixing is Stage 4.

```powershell
python -m cleanslate detect data\runs\<run folder>
```

Use a folder created by `ingest`. The command checks the manifest and the hash
of the input copy (the same checks as `profile`), profiles each sheet in
memory, runs every detector on every sheet that has data rows, and writes
`anomalies.json` beside the manifest. The terminal prints the report path, the
total number of findings and the count per kind, never cell values. Running it
again gives identical bytes, because findings are sorted.

What it detects (kind, proposed color):

| Kind             | Proposed color | What it means                                  |
|------------------|----------------|------------------------------------------------|
| missing_value    | Blue           | empty cell in a mostly filled column           |
| negative_value   | Red            | negative number in a quantity, price or amount |
| invalid_email    | Red            | text in an email column without a valid shape  |
| impossible_date  | Red            | a date that does not exist on the calendar     |
| outlier_value    | Orange         | number far outside its column (IQR fences)     |
| exact_duplicate  | Purple         | row repeating an earlier row in every field    |
| near_duplicate   | Purple         | row equal to an earlier one ignoring case and spaces |
| category_variant | Yellow         | spelling differs from the most common spelling |
| date_format      | Yellow         | date written differently from most of its column |
| messy_text       | Yellow         | extra spaces or unusual letter case in free text |

Each finding records the sheet, the 0-based grid row and column, the column
name, the kind, a rule id, a fixed explanation, a confidence (high, medium or
low), and for duplicates the earlier row it repeats. Color is not stored: it is
derived from the kind, and `cleanslate.detection.resolve` picks one winning
color per cell when several findings overlap (red, then blue, then orange, then
yellow). All findings are kept, even when they overlap.

Privacy: a finding's `value` is capped at 100 characters. It is masked (every
letter and digit becomes `*`) for columns the profile flags as personal data
and always for email columns. Explanations are fixed templates and never
contain cell content. Duplicate findings are row-level and carry no value. For
other columns `anomalies.json` does contain short real values, so treat the
file like your data.

Thresholds (minimum column size, outlier factor, name hints for the negative
check, and so on) are named parameters in the detector modules, not hidden
numbers. A detector stays silent when a column is too small or too uniform to
judge.

Exit codes are the same as `profile`: `0` success, `1` unusable run folder,
`2` wrong usage, `3` the input copy no longer matches its recorded hash.

Evaluation: against the generated sample, one command compares the report with
the ground-truth file and prints precision and recall per kind, with the exact
missed and extra cells:

```powershell
python scripts/evaluate_detection.py data\runs\<run folder>
```

On the sample (74 findings), eight kinds score 1.00 for both precision and
recall. Two known gaps are documented, not hidden:

- Country codes such as `JP` and `IN` are not recognized as variants of
  `Japan` and `India` (recall 0.75 for category variants). That needs a lookup
  list.
- Four near-duplicate customers also have messy text, so messy-text precision
  is 0.67. They are real findings that the truth file lists under
  near_duplicate.

These numbers come from one synthetic file made by the author's generator, so
they show that the detectors do what they were designed to do, not how they
will perform on other files. Impossible dates are checked by the detector, but
the Stage 2 profile only counts shapes, so its `impossible` count does not
catch them.

## Sample data

```powershell
python scripts/make_messy_sample.py
```

Writes `data\samples\messy_orders.xlsx`, a deliberately dirty workbook, and
`messy_orders.truth.json`, a ground-truth file listing every planted problem
(sheet, row, column, color category and kind). Both are git-ignored. The data
is repeatable for a given `--seed`, but the `.xlsx` bytes are not, because
Excel files embed their save time, so compare cell values and never file
hashes. The truth file is used only by tests and by
`scripts/evaluate_detection.py`; no detector reads it.

## Development

```powershell
python -m pytest -v            # run tests
python -m ruff check .         # lint
python -m ruff format .        # format
```

Requires Python 3.11 or newer.

## Roadmap

0 Foundation | 1 Ingest and original protection | 2 Profiling |
3 Anomaly detection | 4 Cleaning engine and change log |
5 Color-coded, print-ready Excel output | 6 LLM reasoning layer |
7 Review UI and download | 8 Insights | 9 Evaluation, hardening, release

## License

MIT