"""Profile one sheet: find the table, name its columns, profile each one."""

import hashlib

import pandas as pd

from cleanslate.profiling.column import profile_column
from cleanslate.profiling.header import detect_header
from cleanslate.profiling.kinds import Kind, classify_value
from cleanslate.profiling.models import ProfileLimits, SheetProfile

# Duplicate detection keeps one 16-byte digest per distinct row, so it is
# skipped above this many data rows.
DUPLICATE_ROW_CAP = 200_000

_BLANK_KINDS = (Kind.EMPTY, Kind.WHITESPACE)
_NO_HEADER_WARNING = "No header row detected; columns are named by position."


def count_duplicate_rows(data: pd.DataFrame) -> int:
    """Count data rows that exactly repeat an earlier row.

    Cells match when both kind and text are equal, so 5 and "5" differ and
    all missing values match. Fully blank rows are never counted.
    """
    seen: set[bytes] = set()
    duplicates = 0
    for row in data.itertuples(index=False, name=None):
        kinds = [classify_value(v) for v in row]
        if all(k in _BLANK_KINDS for k in kinds):
            continue
        key = tuple(
            (k.value, "" if k == Kind.EMPTY else str(v))
            for k, v in zip(kinds, row, strict=True)
        )
        digest = hashlib.blake2b(repr(key).encode("utf-8"), digest_size=16).digest()
        if digest in seen:
            duplicates += 1
        else:
            seen.add(digest)
    return duplicates


def profile_sheet(
    name: str,
    state: str,
    grid: pd.DataFrame,
    limits: ProfileLimits | None = None,
) -> SheetProfile:
    """Profile one raw sheet grid (integer column labels, no header applied).

    Rows above the header (titles) are not profiled and not recorded. Rows
    below it, including blank ones, are the data rows.
    """
    if limits is None:
        limits = ProfileLimits()
    header = detect_header(grid, max_scan_rows=limits.header_scan_rows)
    n_cols = grid.shape[1]
    warnings: list[str] = []

    if header.first_data_row is None:
        data = grid.iloc[0:0]
    else:
        data = grid.iloc[header.first_data_row :]

    if header.header_row is None:
        header_cells: list[object] = [None] * n_cols
        if header.first_data_row is not None:
            warnings.append(_NO_HEADER_WARNING)
    else:
        header_cells = grid.iloc[header.header_row].tolist()

    columns = [
        profile_column(c, header_cells[c], data.iloc[:, c].tolist(), limits)
        for c in range(n_cols)
    ]

    n_data_rows = len(data)
    duplicate_rows: int | None = None
    if n_data_rows > DUPLICATE_ROW_CAP:
        warnings.append(
            f"Duplicate rows not computed: more than {DUPLICATE_ROW_CAP} data rows."
        )
    else:
        duplicate_rows = count_duplicate_rows(data)

    return SheetProfile(
        name=name,
        state=state,
        header_row=header.header_row,
        first_data_row=header.first_data_row,
        n_data_rows=n_data_rows,
        n_cols=n_cols,
        duplicate_rows=duplicate_rows,
        columns=columns,
        warnings=warnings,
    )
