"""Text summary for one column: length, spacing and case counts."""

import re
from collections.abc import Iterable

from cleanslate.profiling.kinds import Kind, classify_value
from cleanslate.profiling.models import TextSummary

_MULTI_SPACE = re.compile(r"\s{2,}")


def text_summary(values: Iterable[object]) -> TextSummary | None:
    """Describe the text cells of a column, or None if it has none."""
    count = 0
    min_length = 0
    max_length = 0
    n_edge = n_multi = n_upper = n_lower = 0

    for value in values:
        if classify_value(value) != Kind.TEXT:
            continue
        text = str(value)
        length = len(text)
        if count == 0:
            min_length = max_length = length
        else:
            min_length = min(min_length, length)
            max_length = max(max_length, length)
        count += 1

        stripped = text.strip()
        if stripped != text:
            n_edge += 1
        if _MULTI_SPACE.search(stripped):
            n_multi += 1
        if text.isupper():
            n_upper += 1
        if text.islower():
            n_lower += 1

    if count == 0:
        return None
    return TextSummary(
        count=count,
        min_length=min_length,
        max_length=max_length,
        n_edge_whitespace=n_edge,
        n_multi_space=n_multi,
        n_all_upper=n_upper,
        n_all_lower=n_lower,
    )
