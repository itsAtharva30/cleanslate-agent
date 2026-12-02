"""Classify cell values into value kinds."""

from collections import Counter
from collections.abc import Iterable
from datetime import date
from enum import StrEnum
from numbers import Integral, Real

import pandas as pd

from cleanslate.profiling.models import KindCounts


class Kind(StrEnum):
    """Value kinds. Each value matches a field name of KindCounts."""

    INTEGER = "integer"
    FLOATING = "floating"
    BOOLEAN = "boolean"
    DATE = "date"
    TEXT = "text"
    EMPTY = "empty"
    WHITESPACE = "whitespace"


def classify_value(value: object) -> Kind:
    """Put one cell value into a kind. The order of the checks matters."""
    if isinstance(value, str):
        if value == "":
            return Kind.EMPTY
        if value.strip() == "":
            return Kind.WHITESPACE
        return Kind.TEXT
    if pd.isna(value):  # None, NaN, NaT: must come before the number checks
        return Kind.EMPTY
    if isinstance(value, bool):  # must come before Integral: True is an int
        return Kind.BOOLEAN
    if isinstance(value, Integral):
        return Kind.INTEGER
    if isinstance(value, Real):
        return Kind.FLOATING
    if isinstance(value, date):  # datetime and pd.Timestamp are subclasses
        return Kind.DATE
    return Kind.TEXT  # fallback for unexpected types


def count_kinds(values: Iterable[object]) -> KindCounts:
    """Count how many values of each kind there are."""
    counts = Counter(classify_value(v).value for v in values)
    return KindCounts(**counts)
