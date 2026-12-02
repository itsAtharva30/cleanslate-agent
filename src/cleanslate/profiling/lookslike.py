"""The 'looks like' layer: text cells that resemble numbers or dates."""

import re
from collections import Counter
from collections.abc import Iterable

from cleanslate.profiling.frequent import value_shape
from cleanslate.profiling.kinds import Kind, classify_value
from cleanslate.profiling.models import DateFormatEvidence, LooksLikeSummary

_NUMBER = re.compile(r"[+-]?(?:\d+|\d{1,3}(?:,\d{3})+)(?:\.\d+)?", re.ASCII)
_LEADING_ZERO = re.compile(r"[+-]?0\d", re.ASCII)
_ISO_DATE = re.compile(r"\d{4}-\d{2}-\d{2}", re.ASCII)
_PART_DATE = re.compile(r"(\d{1,2})([/.-])(\d{1,2})\2(\d{4})", re.ASCII)


def _order_evidence(first: int, second: int) -> str:
    """Which date order do the two leading numbers support?"""
    in_range = 1 <= first <= 31 and 1 <= second <= 31
    if not in_range or (first > 12 and second > 12):
        return "impossible"
    if first > 12:
        return "day_first"
    if second > 12:
        return "month_first"
    return "ambiguous"


def looks_like(values: Iterable[object]) -> LooksLikeSummary | None:
    """Describe what the text cells of a column resemble, or None if no text."""
    n_text = n_number = n_zero = n_date = 0
    tally: dict[str, Counter] = {}

    for value in values:
        if classify_value(value) != Kind.TEXT:
            continue
        n_text += 1
        text = str(value).strip()

        if _NUMBER.fullmatch(text):
            n_number += 1
            if _LEADING_ZERO.match(text):
                n_zero += 1
        elif _ISO_DATE.fullmatch(text):
            n_date += 1
            tally.setdefault(value_shape(text), Counter())["count"] += 1
        elif match := _PART_DATE.fullmatch(text):
            n_date += 1
            entry = tally.setdefault(value_shape(text), Counter())
            entry["count"] += 1
            entry[_order_evidence(int(match[1]), int(match[3]))] += 1

    if n_text == 0:
        return None

    formats = [
        DateFormatEvidence(shape=shape, **entry)
        for shape, entry in sorted(tally.items(), key=lambda i: (-i[1]["count"], i[0]))
    ]
    return LooksLikeSummary(
        n_text=n_text,
        n_number_like=n_number,
        n_leading_zero=n_zero,
        n_date_like=n_date,
        date_formats=formats,
    )
