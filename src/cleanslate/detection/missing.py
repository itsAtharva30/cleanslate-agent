"""Detect missing values (kind: missing_value).

A cell is missing when it is empty or holds only whitespace. Two guards keep
this from over-reporting: fully blank rows are skipped (they are padding), and
a column is only checked when it is mostly filled, because in a sparse column
empty cells are normal.
"""

from cleanslate.detection.models import Anomaly, AnomalyKind, Confidence
from cleanslate.detection.table import TableView
from cleanslate.profiling.kinds import classify_value

DEFAULT_MIN_FILL = 0.8
HIGH_CONFIDENCE_FILL = 0.95

# classify_value result -> (rule id, reason). Reasons never contain cell content.
_RULES = {
    "empty": (
        "empty_cell",
        "cell is empty in a column that is otherwise filled",
    ),
    "whitespace": (
        "whitespace_only_cell",
        "cell holds only spaces in a column that is otherwise filled",
    ),
}


def _blank_label(value: object) -> str | None:
    """'empty' or 'whitespace' for a missing cell, else None."""
    label = str(classify_value(value))
    return label if label in _RULES else None


def detect_missing(
    table: TableView, min_fill: float = DEFAULT_MIN_FILL
) -> list[Anomaly]:
    """Report missing cells in mostly-filled columns of non-blank rows."""
    labels = [[_blank_label(v) for v in col.values] for col in table.columns]
    blank_rows = {
        i
        for i in range(table.n_rows)
        if all(col_labels[i] is not None for col_labels in labels)
    }
    considered = [i for i in range(table.n_rows) if i not in blank_rows]
    if not considered:
        return []

    findings: list[Anomaly] = []
    for col, col_labels in zip(table.columns, labels, strict=True):
        missing = [i for i in considered if col_labels[i] is not None]
        if not missing:
            continue
        fill = 1 - len(missing) / len(considered)
        if fill < min_fill:
            continue
        confidence = (
            Confidence.HIGH if fill >= HIGH_CONFIDENCE_FILL else Confidence.MEDIUM
        )
        for i in missing:
            rule, reason = _RULES[col_labels[i]]
            findings.append(
                Anomaly(
                    sheet=table.sheet,
                    grid_row=table.grid_row(i),
                    grid_col=col.position,
                    column_name=col.name,
                    kind=AnomalyKind.MISSING_VALUE,
                    rule=rule,
                    reason=reason,
                    value=None,
                    confidence=confidence,
                )
            )
    return findings
