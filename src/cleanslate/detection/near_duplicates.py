"""Detect near-duplicate rows (kind: near_duplicate).

Two rows are near duplicates when every cell matches after normalization
(trim, collapse inner spaces, ignore case; empty and whitespace-only cells
match each other) but the rows are not exact repeats. Exact repeats are left
to the exact-duplicate detector. The later row is reported and points at the
first row with the same normalized key. Fully blank rows are skipped.
"""

from cleanslate.detection.models import Anomaly, AnomalyKind, Confidence
from cleanslate.detection.table import TableView
from cleanslate.profiling.kinds import classify_value

_BLANK_LABELS = {"empty", "whitespace"}


def _normalized_cell(label: str, value: object) -> tuple[str, str]:
    if label in _BLANK_LABELS:
        return ("blank", "")
    if label == "text":
        return ("text", " ".join(str(value).split()).casefold())
    return (label, str(value))


def detect_near_duplicates(table: TableView) -> list[Anomaly]:
    """Report rows that match an earlier row after normalization."""
    seen_exact: set[tuple] = set()
    first_by_normalized: dict[tuple, int] = {}
    findings: list[Anomaly] = []
    for i in range(table.n_rows):
        cells = [col.values[i] for col in table.columns]
        labels = [str(classify_value(v)) for v in cells]
        if all(label in _BLANK_LABELS for label in labels):
            continue
        exact = tuple(
            (label, "" if label == "empty" else str(value))
            for label, value in zip(labels, cells, strict=True)
        )
        normalized = tuple(
            _normalized_cell(label, value)
            for label, value in zip(labels, cells, strict=True)
        )
        first = first_by_normalized.setdefault(normalized, i)
        is_exact_repeat = exact in seen_exact
        seen_exact.add(exact)
        if first == i or is_exact_repeat:
            continue
        findings.append(
            Anomaly(
                sheet=table.sheet,
                grid_row=table.grid_row(i),
                kind=AnomalyKind.NEAR_DUPLICATE,
                rule="normalized_row_repeat",
                reason="matches an earlier row after ignoring case and extra spaces",
                related_grid_row=table.grid_row(first),
                confidence=Confidence.MEDIUM,
            )
        )
    return findings
