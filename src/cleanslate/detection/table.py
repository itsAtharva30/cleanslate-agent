"""A column-at-a-time view of one sheet's data rows, for detectors.

The view is built from the raw grid and the SheetProfile, so detectors use the
same header and data-start positions as the profile. Positions are 0-based
grid positions (grid row 0 is Excel row 1).
"""

from dataclasses import dataclass

import pandas as pd
from openpyxl.utils import get_column_letter

from cleanslate.profiling.models import MAX_VALUE_CHARS, SheetProfile
from cleanslate.profiling.pii import mask_value


@dataclass(frozen=True)
class ColumnView:
    """One column of data rows (header and title rows excluded)."""

    position: int
    name: str
    pii: bool
    values: tuple[object, ...]


@dataclass(frozen=True)
class TableView:
    """The data rows of one sheet, split by column."""

    sheet: str
    first_data_row: int
    n_rows: int
    columns: tuple[ColumnView, ...]

    def grid_row(self, index: int) -> int:
        """Grid row of the index-th data row."""
        return self.first_data_row + index


def build_table(grid: pd.DataFrame, profile: SheetProfile) -> TableView | None:
    """Build the view, or None when the sheet has no data rows."""
    if profile.first_data_row is None:
        return None
    if grid.shape[1] != profile.n_cols:
        raise ValueError(
            f"grid has {grid.shape[1]} columns but the profile has {profile.n_cols}"
        )
    data = grid.iloc[profile.first_data_row :]
    columns = tuple(
        ColumnView(
            position=col.position,
            name=col.name,
            pii=col.pii_suspect,
            values=tuple(data.iloc[:, col.position].tolist()),
        )
        for col in profile.columns
    )
    return TableView(
        sheet=profile.name,
        first_data_row=profile.first_data_row,
        n_rows=len(data),
        columns=columns,
    )


def excel_ref(grid_row: int, grid_col: int | None = None) -> str:
    """Excel-style reference: (13, 2) -> 'C14'. Row-level: (203, None) -> '204'."""
    if grid_col is None:
        return str(grid_row + 1)
    return f"{get_column_letter(grid_col + 1)}{grid_row + 1}"


def safe_value(value: object, pii: bool) -> str | None:
    """The only form of a cell that may be stored in a finding.

    Empty cells give None. PII columns are masked. Everything is capped.
    """
    if value is None or (not isinstance(value, str) and pd.isna(value)):
        return None
    if pii:
        return mask_value(value)
    return str(value)[:MAX_VALUE_CHARS]
