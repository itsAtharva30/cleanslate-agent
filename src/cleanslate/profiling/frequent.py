"""Capped frequent values and value shapes for one column."""

from collections import Counter
from collections.abc import Hashable, Iterable, Iterator

from cleanslate.profiling.kinds import Kind, classify_value
from cleanslate.profiling.models import (
    MAX_TOP_VALUES,
    MAX_VALUE_CHARS,
    FrequentShape,
    FrequentValue,
    ProfileLimits,
)


def _clip(text: str) -> str:
    return text[:MAX_VALUE_CHARS]


def _limit(limit: int | None) -> int:
    wanted = ProfileLimits().max_top_values if limit is None else limit
    return max(0, min(wanted, MAX_TOP_VALUES))


def _count_capped(keys: Iterable[Hashable], cap: int) -> Counter:
    """Count keys, tracking at most cap different ones."""
    counter: Counter = Counter()
    for key in keys:
        if key in counter or len(counter) < cap:
            counter[key] += 1
    return counter


def _value_keys(values: Iterable[object]) -> Iterator[tuple[Kind, str]]:
    for value in values:
        kind = classify_value(value)
        if kind not in (Kind.EMPTY, Kind.WHITESPACE):
            yield kind, _clip(str(value))


def top_values(
    values: Iterable[object],
    limit: int | None = None,
    distinct_cap: int | None = None,
) -> list[FrequentValue]:
    """Most frequent non-blank values, as short display strings."""
    cap = ProfileLimits().distinct_cap if distinct_cap is None else distinct_cap
    counter = _count_capped(_value_keys(values), cap)
    ranked = sorted(
        counter.items(), key=lambda item: (-item[1], item[0][1], item[0][0])
    )
    return [
        FrequentValue(value=text, count=n) for (_, text), n in ranked[: _limit(limit)]
    ]


def value_shape(text: str) -> str:
    """Replace digits with 9, uppercase with A, lowercase with a."""
    out = []
    for ch in text[:MAX_VALUE_CHARS]:
        if ch.isdigit():
            out.append("9")
        elif ch.isalpha():
            out.append("A" if ch.isupper() else "a")
        else:
            out.append(ch)
    return "".join(out)


def _shape_keys(values: Iterable[object]) -> Iterator[str]:
    for value in values:
        if classify_value(value) == Kind.TEXT:
            yield value_shape(str(value))


def top_shapes(
    values: Iterable[object],
    limit: int | None = None,
    distinct_cap: int | None = None,
) -> list[FrequentShape]:
    """Most frequent shapes of the text cells in a column."""
    cap = ProfileLimits().distinct_cap if distinct_cap is None else distinct_cap
    counter = _count_capped(_shape_keys(values), cap)
    ranked = sorted(counter.items(), key=lambda item: (-item[1], item[0]))
    return [FrequentShape(shape=shape, count=n) for shape, n in ranked[: _limit(limit)]]
