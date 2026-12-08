"""Detect minority date formats (kind: date_format).

In a date column, the dominant format (by shape, as in the profile) is the
standard. Dates written in another format are reported when the dominant
format covers a clear majority. Whether a date exists is another detector's
question: 2026-02-30 has the ISO shape, so it is not a format finding.
"""

from collections import Counter

from cleanslate.detection.dates import _is_date_column, _is_date_like
from cleanslate.detection.models import Anomaly, AnomalyKind, Confidence
from cleanslate.detection.table import TableView, safe_value
from cleanslate.profiling.frequent import value_shape

MIN_DOMINANT_SHARE = 0.6
HIGH_CONFIDENCE_SHARE = 0.9


def _format_of(value: object) -> str:
    if isinstance(value, str):
        return value_shape(value.strip())
    return "date_cell"


def detect_date_formats(table: TableView) -> list[Anomaly]:
    """Report dates whose format differs from the column's dominant format."""
    findings: list[Anomaly] = []
    for col in table.columns:
        if not _is_date_column(col):
            continue
        formats = [
            (i, _format_of(v)) for i, v in enumerate(col.values) if _is_date_like(v)
        ]
        counts = Counter(f for _, f in formats)
        dominant, n_dominant = counts.most_common(1)[0]
        share = n_dominant / len(formats)
        if share < MIN_DOMINANT_SHARE:
            continue
        confidence = (
            Confidence.HIGH if share >= HIGH_CONFIDENCE_SHARE else Confidence.MEDIUM
        )
        for i, fmt in formats:
            if fmt == dominant:
                continue
            findings.append(
                Anomaly(
                    sheet=table.sheet,
                    grid_row=table.grid_row(i),
                    grid_col=col.position,
                    column_name=col.name,
                    kind=AnomalyKind.DATE_FORMAT,
                    rule="minority_date_format",
                    reason="date is written differently from most of this column",
                    value=safe_value(col.values[i], col.pii),
                    confidence=confidence,
                )
            )
    return findings
