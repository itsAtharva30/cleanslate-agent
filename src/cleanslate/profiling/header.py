"""Find where the table starts in a raw sheet grid."""

import math
from dataclasses import dataclass

import pandas as pd

DEFAULT_MAX_SCAN_ROWS = 30
DEFAULT_MIN_FILL = 0.6


@dataclass(frozen=True)
class HeaderInfo:
    """Where the table starts. None means 'not found'."""

    header_row: int | None
    first_data_row: int | None


def _is_blank(value: object) -> bool:
    if isinstance(value, str):
        return value.strip() == ""
    return bool(pd.isna(value))


def _looks_numeric(text: str) -> bool:
    try:
        float(text.strip().replace(",", ""))
    except ValueError:
        return False
    return True


def _row_is_blank(cells: list[object]) -> bool:
    return all(_is_blank(c) for c in cells)


def _is_header_like(cells: list[object], n_cols: int, min_fill: float) -> bool:
    filled = [c for c in cells if not _is_blank(c)]
    required = min(n_cols, max(2, math.ceil(min_fill * n_cols)))
    if len(filled) < required:
        return False
    if not all(isinstance(c, str) for c in filled):
        return False
    if any(_looks_numeric(c) for c in filled):
        return False
    names = [c.strip().lower() for c in filled]
    return len(set(names)) == len(names)


def _next_non_blank_row(grid: pd.DataFrame, start: int) -> int | None:
    for j in range(start, len(grid)):
        if not _row_is_blank(grid.iloc[j].tolist()):
            return j
    return None


def detect_header(
    grid: pd.DataFrame,
    max_scan_rows: int = DEFAULT_MAX_SCAN_ROWS,
    min_fill: float = DEFAULT_MIN_FILL,
) -> HeaderInfo:
    """Find the header row and first data row of a raw grid (no header applied)."""
    n_rows, n_cols = grid.shape
    if n_rows == 0 or n_cols == 0:
        return HeaderInfo(None, None)

    for i in range(min(n_rows, max_scan_rows)):
        cells = grid.iloc[i].tolist()
        if _is_header_like(cells, n_cols, min_fill):
            first_data = _next_non_blank_row(grid, i + 1)
            if first_data is not None:
                return HeaderInfo(i, first_data)

    return HeaderInfo(None, _next_non_blank_row(grid, 0))
