"""Detect exact duplicate rows (kind: exact_duplicate).

Two rows are equal when every cell has the same kind and the same text, the
same rule the profile uses: 5 and "5" differ, and all empty cells match.
The later row is reported and points at the first occurrence. Fully blank
rows are skipped. Trimming and case folding belong to near-duplicate checks.
"""

from cleanslate.detection.models import Anomaly, AnomalyKind, Confidence
from cleanslate.detection.table import TableView
from cleanslate.profiling.kinds import classify_value

_BLANK_LABELS = {"empty", "whitespace"}


def detect_exact_duplicates(table: TableView) -> list[Anomaly]:
    """Report rows that repeat an earlier row in every field."""
    first_seen: dict[tuple, int] = {}
    findings: list[Anomaly] = []
    for i in range(table.n_rows):
        cells = [col.values[i] for col in table.columns]
        labels = [str(classify_value(v)) for v in cells]
        if all(label in _BLANK_LABELS for label in labels):
            continue
        key = tuple(
            (label, "" if label == "empty" else str(value))
            for label, value in zip(labels, cells, strict=True)
        )
        first = first_seen.setdefault(key, i)
        if first == i:
            continue
        findings.append(
            Anomaly(
                sheet=table.sheet,
                grid_row=table.grid_row(i),
                kind=AnomalyKind.EXACT_DUPLICATE,
                rule="exact_row_repeat",
                reason="every field matches an earlier row",
                related_grid_row=table.grid_row(first),
                confidence=Confidence.HIGH,
            )
        )
    return findings
