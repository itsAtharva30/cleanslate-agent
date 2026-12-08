"""Detect spelling variants of one category (kind: category_variant).

A category column is mostly text with few distinct values once case and
spaces are ignored (country names, status labels). Spellings that collapse to
the same key are variants of one value. The most common spelling is the
canonical one (ties: the one seen first); every other spelling is reported.
"""

from collections import Counter

from cleanslate.detection.models import Anomaly, AnomalyKind, Confidence
from cleanslate.detection.table import TableView, safe_value
from cleanslate.profiling.kinds import classify_value

MIN_FILLED = 20
MAX_DISTINCT = 30
MAX_DISTINCT_SHARE = 0.2
MIN_TEXT_SHARE = 0.8
CLEAR_WINNER_RATIO = 3

_BLANK_LABELS = {"empty", "whitespace"}


def _is_blank(value: object) -> bool:
    return str(classify_value(value)) in _BLANK_LABELS


def _key(text: str) -> str:
    return " ".join(text.split()).casefold()


def detect_category_variants(
    table: TableView,
    min_filled: int = MIN_FILLED,
    max_distinct: int = MAX_DISTINCT,
    max_distinct_share: float = MAX_DISTINCT_SHARE,
) -> list[Anomaly]:
    """Report non-canonical spellings in category columns."""
    findings: list[Anomaly] = []
    for col in table.columns:
        filled = [(i, v) for i, v in enumerate(col.values) if not _is_blank(v)]
        texts = [(i, v) for i, v in filled if isinstance(v, str)]
        if not texts or len(texts) < min_filled:
            continue
        if len(texts) / len(filled) < MIN_TEXT_SHARE:
            continue
        keys = {_key(v) for _, v in texts}
        if len(keys) > max_distinct or len(keys) / len(texts) > max_distinct_share:
            continue

        spellings: dict[str, Counter] = {}
        first_index: dict[str, int] = {}
        for i, v in texts:
            spellings.setdefault(_key(v), Counter())[v] += 1
            first_index.setdefault(v, i)
        canonical = {
            key: min(counter, key=lambda s, c=counter: (-c[s], first_index[s]))
            for key, counter in spellings.items()
        }

        for i, v in texts:
            key = _key(v)
            if v == canonical[key]:
                continue
            counter = spellings[key]
            clear = counter[canonical[key]] >= CLEAR_WINNER_RATIO * counter[v]
            findings.append(
                Anomaly(
                    sheet=table.sheet,
                    grid_row=table.grid_row(i),
                    grid_col=col.position,
                    column_name=col.name,
                    kind=AnomalyKind.CATEGORY_VARIANT,
                    rule="spelling_variant",
                    reason="spelling differs from the most common spelling",
                    value=safe_value(v, col.pii),
                    confidence=Confidence.HIGH if clear else Confidence.LOW,
                )
            )
    return findings
