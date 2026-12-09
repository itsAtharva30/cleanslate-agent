"""Detect impossible calendar dates (kind: impossible_date).

A date column is one where most non-blank cells look like dates (ISO shape,
d/m/yyyy-style shape, or real date objects). In such a column, a text date is
impossible when it does not exist on the calendar. A slash date whose order is
unclear (05/06/2026) is impossible only if neither reading is a real date.
"""

import re
from datetime import date

from cleanslate.detection.models import Anomaly, AnomalyKind, Confidence
from cleanslate.detection.table import ColumnView, TableView, safe_value
from cleanslate.profiling.kinds import classify_value

ISO_DATE = re.compile(r"(\d{4})-(\d{2})-(\d{2})", re.ASCII)
PART_DATE = re.compile(r"(\d{1,2})([/.-])(\d{1,2})\2(\d{4})", re.ASCII)
MIN_DATE_SHARE = 0.6

_BLANK_LABELS = {"empty", "whitespace"}


def _is_blank(value: object) -> bool:
    return str(classify_value(value)) in _BLANK_LABELS


def _exists(year: int, month: int, day: int) -> bool:
    try:
        date(year, month, day)
    except ValueError:
        return False
    return True


def _is_date_like(value: object) -> bool:
    if isinstance(value, date):
        return True
    if not isinstance(value, str):
        return False
    text = value.strip()
    return any(p.fullmatch(text) for p in (ISO_DATE, PART_DATE))


def _is_impossible(value: object) -> bool:
    if not isinstance(value, str):
        return False
    text = value.strip()
    if match := ISO_DATE.fullmatch(text):
        return not _exists(int(match[1]), int(match[2]), int(match[3]))
    if match := PART_DATE.fullmatch(text):
        first, second, year = int(match[1]), int(match[3]), int(match[4])
        return not (_exists(year, second, first) or _exists(year, first, second))
    return False


def _is_date_column(col: ColumnView) -> bool:
    cells = [v for v in col.values if not _is_blank(v)]
    if not cells:
        return False
    return sum(_is_date_like(v) for v in cells) / len(cells) >= MIN_DATE_SHARE


def detect_impossible_date(table: TableView) -> list[Anomaly]:
    """Report dates that do not exist, in columns that mostly hold dates."""
    findings: list[Anomaly] = []
    for col in table.columns:
        if not _is_date_column(col):
            continue
        for i, value in enumerate(col.values):
            if not _is_impossible(value):
                continue
            findings.append(
                Anomaly(
                    sheet=table.sheet,
                    grid_row=table.grid_row(i),
                    grid_col=col.position,
                    column_name=col.name,
                    kind=AnomalyKind.IMPOSSIBLE_DATE,
                    rule="calendar_date_invalid",
                    reason="date does not exist on the calendar",
                    value=safe_value(value, col.pii),
                    confidence=Confidence.HIGH,
                )
            )
    return findings
