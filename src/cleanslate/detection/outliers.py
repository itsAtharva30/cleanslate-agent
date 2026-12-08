"""Detect numeric outliers (kind: outlier_value) with IQR fences.

A value is an outlier when it lies more than ``k`` times the interquartile
range beyond the quartiles. Outliers are suspicious, not proven wrong, so the
confidence is medium and the proposed color (orange) means "keep it".
A column is checked only when it is mostly numeric and has enough numbers for
stable quartiles. A column whose IQR is zero is skipped.
"""

import math
import numbers
import statistics

from cleanslate.detection.models import Anomaly, AnomalyKind, Confidence
from cleanslate.detection.table import TableView, safe_value
from cleanslate.profiling.kinds import classify_value

DEFAULT_K = 3.0
MIN_NUMBERS = 8
MIN_NUMERIC_SHARE = 0.8

_BLANK_LABELS = {"empty", "whitespace"}


def _is_blank(value: object) -> bool:
    return str(classify_value(value)) in _BLANK_LABELS


def _is_number(value: object) -> bool:
    return (
        isinstance(value, numbers.Real)
        and not isinstance(value, bool)
        and math.isfinite(value)
    )


def detect_outliers(
    table: TableView,
    k: float = DEFAULT_K,
    min_numbers: int = MIN_NUMBERS,
    min_numeric_share: float = MIN_NUMERIC_SHARE,
) -> list[Anomaly]:
    """Report numbers outside the IQR fences of mostly-numeric columns."""
    findings: list[Anomaly] = []
    for col in table.columns:
        filled = [v for v in col.values if not _is_blank(v)]
        numbers_here = [v for v in filled if _is_number(v)]
        if len(numbers_here) < min_numbers:
            continue
        if len(numbers_here) / len(filled) < min_numeric_share:
            continue

        q1, _, q3 = statistics.quantiles(numbers_here, n=4)
        iqr = q3 - q1
        if iqr <= 0:
            continue
        low, high = q1 - k * iqr, q3 + k * iqr

        for i, value in enumerate(col.values):
            if not _is_number(value) or low <= value <= high:
                continue
            findings.append(
                Anomaly(
                    sheet=table.sheet,
                    grid_row=table.grid_row(i),
                    grid_col=col.position,
                    column_name=col.name,
                    kind=AnomalyKind.OUTLIER_VALUE,
                    rule="iqr_fence",
                    reason="value is far outside the typical range of its column",
                    value=safe_value(value, col.pii),
                    confidence=Confidence.MEDIUM,
                )
            )
    return findings
