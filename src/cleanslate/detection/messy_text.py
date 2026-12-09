"""Detect messy free text (kind: messy_text).

Two rules, applied to text columns that are not category columns (those
belong to the category-variant detector):
- extra_spaces: edge spaces or repeated inner spaces.
- unusual_letter_case: the cell's case pattern (title, upper, lower, mixed)
  differs from the dominant pattern of its column.
"""

from collections import Counter

from cleanslate.detection.category_variants import (
    MAX_DISTINCT,
    MAX_DISTINCT_SHARE,
    MIN_FILLED,
)
from cleanslate.detection.models import Anomaly, AnomalyKind, Confidence
from cleanslate.detection.table import ColumnView, TableView, safe_value
from cleanslate.profiling.kinds import classify_value

DOMINANT_SHARE = 0.8

_BLANK_LABELS = {"empty", "whitespace"}


def _is_blank(value: object) -> bool:
    return str(classify_value(value)) in _BLANK_LABELS


def _clean(text: str) -> str:
    return " ".join(text.split())


def _case_pattern(text: str) -> str | None:
    """title / upper / lower / mixed, or None when the text has no letters."""
    if not any(ch.isupper() or ch.islower() for ch in text):
        return None
    if text.istitle():
        return "title"
    if text.isupper():
        return "upper"
    if text.islower():
        return "lower"
    return "mixed"


def _is_category_column(texts: list[tuple[int, str]]) -> bool:
    keys = {_clean(v).casefold() for _, v in texts}
    return (
        len(texts) >= MIN_FILLED
        and len(keys) <= MAX_DISTINCT
        and len(keys) / len(texts) <= MAX_DISTINCT_SHARE
    )


def _finding(
    table: TableView,
    col: ColumnView,
    i: int,
    v: str,
    rule: str,
    reason: str,
    confidence: Confidence,
) -> Anomaly:
    return Anomaly(
        sheet=table.sheet,
        grid_row=table.grid_row(i),
        grid_col=col.position,
        column_name=col.name,
        kind=AnomalyKind.MESSY_TEXT,
        rule=rule,
        reason=reason,
        value=safe_value(v, col.pii),
        confidence=confidence,
    )


def detect_messy_text(table: TableView, min_cased: int = MIN_FILLED) -> list[Anomaly]:
    """Report spacing and letter-case problems in free-text columns."""
    findings: list[Anomaly] = []
    for col in table.columns:
        texts = [
            (i, v)
            for i, v in enumerate(col.values)
            if isinstance(v, str) and not _is_blank(v)
        ]
        if not texts or _is_category_column(texts):
            continue

        for i, v in texts:
            if _clean(v) != v:
                findings.append(
                    _finding(
                        table,
                        col,
                        i,
                        v,
                        "extra_spaces",
                        "has edge spaces or repeated spaces",
                        Confidence.HIGH,
                    )
                )

        patterns = [(i, v, _case_pattern(_clean(v))) for i, v in texts]
        cased = [(i, v, p) for i, v, p in patterns if p is not None]
        if len(cased) < min_cased:
            continue
        dominant, n_dominant = Counter(p for _, _, p in cased).most_common(1)[0]
        if n_dominant / len(cased) < DOMINANT_SHARE:
            continue
        for i, v, p in cased:
            if p != dominant:
                findings.append(
                    _finding(
                        table,
                        col,
                        i,
                        v,
                        "unusual_letter_case",
                        "letter case differs from most of this column",
                        Confidence.MEDIUM,
                    )
                )
    return findings
