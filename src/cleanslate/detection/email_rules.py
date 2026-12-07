"""Detect invalid email addresses (kind: invalid_email).

A deliberately simple shape check: one '@', a non-empty local part, and a
domain made of non-empty dot-separated parts with at least one dot. Only email
columns are checked: by header name, or by content when most text cells hold
an '@'. Blank cells are left to the missing-value detector.
"""

import re

from cleanslate.detection.models import Anomaly, AnomalyKind, Confidence
from cleanslate.detection.table import ColumnView, TableView, safe_value
from cleanslate.profiling.kinds import classify_value

EMAIL_SHAPE = re.compile(r"[^@\s]+@[^@\s.]+(\.[^@\s.]+)+")
EMAIL_NAME = re.compile(r"e-?mail", re.IGNORECASE)
MIN_AT_SHARE = 0.6

_BLANK_LABELS = {"empty", "whitespace"}


def _is_blank(value: object) -> bool:
    return str(classify_value(value)) in _BLANK_LABELS


def _is_email_column(col: ColumnView) -> bool:
    if EMAIL_NAME.search(col.name):
        return True
    texts = [v for v in col.values if isinstance(v, str) and v.strip()]
    if not texts:
        return False
    with_at = sum("@" in v for v in texts)
    return with_at / len(texts) >= MIN_AT_SHARE


def _is_valid(value: object) -> bool:
    return isinstance(value, str) and EMAIL_SHAPE.fullmatch(value.strip()) is not None


def detect_invalid_email(table: TableView) -> list[Anomaly]:
    """Report cells in email columns that do not look like an email address."""
    findings: list[Anomaly] = []
    for col in table.columns:
        if not _is_email_column(col):
            continue
        for i, value in enumerate(col.values):
            if _is_blank(value) or _is_valid(value):
                continue
            findings.append(
                Anomaly(
                    sheet=table.sheet,
                    grid_row=table.grid_row(i),
                    grid_col=col.position,
                    column_name=col.name,
                    kind=AnomalyKind.INVALID_EMAIL,
                    rule="email_shape",
                    reason="does not look like an email address",
                    # Always masked: email values are personal data even when
                    # the profile did not flag this column.
                    value=safe_value(value, True),
                    confidence=Confidence.HIGH,
                )
            )
    return findings
