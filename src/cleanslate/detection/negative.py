"""Detect negative numbers in columns that should not hold them.

Whether a column may be negative is a business fact, so it is a setting: a
column is checked when its header contains one of ``name_hints``. Only real
numbers are checked; text that looks like a number is a different problem.
"""

import numbers
from collections.abc import Sequence

from cleanslate.detection.models import Anomaly, AnomalyKind, Confidence
from cleanslate.detection.table import TableView, safe_value

# Kept long on purpose: a substring hint like "count" would match "country".
DEFAULT_NAME_HINTS = ("quantity", "qty", "price", "amount", "units")


def _is_negative(value: object) -> bool:
    return isinstance(value, numbers.Real) and not isinstance(value, bool) and value < 0


def detect_negative(
    table: TableView, name_hints: Sequence[str] = DEFAULT_NAME_HINTS
) -> list[Anomaly]:
    """Report negative numbers in columns whose header matches a hint."""
    hints = [h.lower() for h in name_hints]
    findings: list[Anomaly] = []
    for col in table.columns:
        lowered = col.name.lower()
        if not any(h in lowered for h in hints):
            continue
        for i, value in enumerate(col.values):
            if not _is_negative(value):
                continue
            findings.append(
                Anomaly(
                    sheet=table.sheet,
                    grid_row=table.grid_row(i),
                    grid_col=col.position,
                    column_name=col.name,
                    kind=AnomalyKind.NEGATIVE_VALUE,
                    rule="negative_number",
                    reason="value is negative in a column that should not be",
                    value=safe_value(value, col.pii),
                    confidence=Confidence.HIGH,
                )
            )
    return findings
