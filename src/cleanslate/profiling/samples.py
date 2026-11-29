"""Deterministic, optionally masked samples of a column's values."""

import hashlib
from collections.abc import Iterable

from cleanslate.profiling.kinds import Kind, classify_value
from cleanslate.profiling.models import MAX_SAMPLES, MAX_VALUE_CHARS, ProfileLimits
from cleanslate.profiling.pii import mask_value


def _digest(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def sample_values(
    values: Iterable[object],
    limit: int | None = None,
    mask: bool = False,
    distinct_cap: int | None = None,
) -> list[str]:
    """Pick a few distinct non-blank values, the same ones on every run.

    Values are ranked by SHA-256 digest, so row order does not matter. If the
    column has more than distinct_cap distinct values, only the first
    distinct_cap seen are considered.
    """
    cap = ProfileLimits().distinct_cap if distinct_cap is None else distinct_cap
    wanted = ProfileLimits().max_samples if limit is None else limit
    wanted = max(0, min(wanted, MAX_SAMPLES))

    distinct: set[str] = set()
    for value in values:
        if classify_value(value) in (Kind.EMPTY, Kind.WHITESPACE):
            continue
        text = str(value)[:MAX_VALUE_CHARS]
        if text in distinct or len(distinct) < cap:
            distinct.add(text)

    samples: list[str] = []
    seen: set[str] = set()
    for text in sorted(distinct, key=lambda t: (_digest(t), t)):
        if len(samples) == wanted:
            break
        shown = mask_value(text) if mask else text
        if shown in seen:
            continue
        seen.add(shown)
        samples.append(shown)
    return samples
