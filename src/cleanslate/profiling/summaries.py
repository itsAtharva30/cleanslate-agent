"""Numeric and date summaries for one column."""

import math
import statistics
from collections.abc import Iterable
from datetime import date, datetime

from cleanslate.profiling.kinds import Kind, classify_value
from cleanslate.profiling.models import DateSummary, NumericSummary


def numeric_summary(values: Iterable[object]) -> NumericSummary | None:
    """Summarize the real numbers in a column, or None if there are none."""
    numbers: list[float] = []
    for value in values:
        if classify_value(value) in (Kind.INTEGER, Kind.FLOATING):
            number = float(value)
            if math.isfinite(number):
                numbers.append(number)
    if not numbers:
        return None
    if len(numbers) == 1:
        q1 = q3 = numbers[0]
    else:
        q1, _, q3 = statistics.quantiles(numbers, n=4, method="inclusive")
    return NumericSummary(
        count=len(numbers),
        minimum=min(numbers),
        maximum=max(numbers),
        mean=statistics.fmean(numbers),
        median=statistics.median(numbers),
        q1=q1,
        q3=q3,
    )


def _to_day(value: object) -> date:
    """Reduce a date, datetime or Timestamp to its calendar day."""
    return value.date() if isinstance(value, datetime) else value


def date_summary(values: Iterable[object]) -> DateSummary | None:
    """Summarize the real date cells in a column, or None if there are none."""
    days = [_to_day(v) for v in values if classify_value(v) == Kind.DATE]
    if not days:
        return None
    return DateSummary(
        count=len(days),
        earliest=min(days).isoformat(),
        latest=max(days).isoformat(),
    )
