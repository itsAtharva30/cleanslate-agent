"""Per-column statistics, computed in a single pass."""

from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass

from cleanslate.profiling.kinds import Kind, classify_value
from cleanslate.profiling.models import KindCounts, ProfileLimits


@dataclass(frozen=True)
class ColumnCounts:
    """Counts for one column."""

    n_values: int
    kinds: KindCounts
    distinct_count: int
    distinct_capped: bool


def _hashable(value: object) -> object:
    """Return the value itself, or its repr if it cannot be hashed."""
    try:
        hash(value)
    except TypeError:
        return repr(value)
    return value


def column_counts(
    values: Iterable[object], distinct_cap: int | None = None
) -> ColumnCounts:
    """Count cells, kinds and distinct non-blank values in one pass."""
    cap = ProfileLimits().distinct_cap if distinct_cap is None else distinct_cap
    kind_counter: Counter[str] = Counter()
    seen: set[tuple[Kind, object]] = set()
    capped = False
    n_values = 0

    for value in values:
        n_values += 1
        kind = classify_value(value)
        kind_counter[kind.value] += 1
        if kind in (Kind.EMPTY, Kind.WHITESPACE):
            continue
        key = (kind, _hashable(value))
        if key in seen:
            continue
        if len(seen) < cap:
            seen.add(key)
        else:
            capped = True

    return ColumnCounts(
        n_values=n_values,
        kinds=KindCounts(**kind_counter),
        distinct_count=len(seen),
        distinct_capped=capped,
    )
