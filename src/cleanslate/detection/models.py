"""Models for anomaly findings.

A finding says WHERE something looks wrong and WHY. It never holds a full cell
value: ``value`` is short (and masked for PII columns) and ``reason`` is a
template that is never built from cell content.

Positions are 0-based grid positions, the same convention as profile.json.
Grid row 0 is Excel row 1.
"""

from enum import StrEnum
from typing import Annotated, Self

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    NonNegativeInt,
    model_validator,
)

from cleanslate.profiling.models import ShortText

ANOMALY_SCHEMA_VERSION = 1


class AnomalyKind(StrEnum):
    """What is wrong. Generic on purpose: no sample-specific names."""

    MISSING_VALUE = "missing_value"
    NEGATIVE_VALUE = "negative_value"
    INVALID_EMAIL = "invalid_email"
    IMPOSSIBLE_DATE = "impossible_date"
    OUTLIER_VALUE = "outlier_value"
    EXACT_DUPLICATE = "exact_duplicate"
    NEAR_DUPLICATE = "near_duplicate"
    CATEGORY_VARIANT = "category_variant"
    DATE_FORMAT = "date_format"
    MESSY_TEXT = "messy_text"


class Category(StrEnum):
    MISSING = "missing"
    INVALID = "invalid"
    OUTLIER = "outlier"
    DUPLICATE = "duplicate"
    FORMAT = "format"


class Color(StrEnum):
    """The fixed legend. A proposed color: stages 4 and 5 make it final."""

    RED = "red"
    ORANGE = "orange"
    YELLOW = "yellow"
    BLUE = "blue"
    PURPLE = "purple"


class Confidence(StrEnum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


_CATEGORY_BY_KIND: dict[AnomalyKind, Category] = {
    AnomalyKind.MISSING_VALUE: Category.MISSING,
    AnomalyKind.NEGATIVE_VALUE: Category.INVALID,
    AnomalyKind.INVALID_EMAIL: Category.INVALID,
    AnomalyKind.IMPOSSIBLE_DATE: Category.INVALID,
    AnomalyKind.OUTLIER_VALUE: Category.OUTLIER,
    AnomalyKind.EXACT_DUPLICATE: Category.DUPLICATE,
    AnomalyKind.NEAR_DUPLICATE: Category.DUPLICATE,
    AnomalyKind.CATEGORY_VARIANT: Category.FORMAT,
    AnomalyKind.DATE_FORMAT: Category.FORMAT,
    AnomalyKind.MESSY_TEXT: Category.FORMAT,
}

_COLOR_BY_CATEGORY: dict[Category, Color] = {
    Category.MISSING: Color.BLUE,
    Category.INVALID: Color.RED,
    Category.OUTLIER: Color.ORANGE,
    Category.DUPLICATE: Color.PURPLE,
    Category.FORMAT: Color.YELLOW,
}


def category_of(kind: AnomalyKind) -> Category:
    return _CATEGORY_BY_KIND[kind]


def color_of(kind: AnomalyKind) -> Color:
    return _COLOR_BY_CATEGORY[category_of(kind)]


RuleId = Annotated[
    str, Field(min_length=1, max_length=60, pattern=r"^[a-z][a-z0-9_]*$")
]
Reason = Annotated[str, Field(min_length=1, max_length=200)]


class Anomaly(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    sheet: str
    grid_row: NonNegativeInt
    grid_col: NonNegativeInt | None = None
    column_name: ShortText | None = None
    kind: AnomalyKind
    rule: RuleId
    reason: Reason
    value: ShortText | None = None
    related_grid_row: NonNegativeInt | None = None
    confidence: Confidence

    @model_validator(mode="after")
    def _check_related_row(self) -> Self:
        is_duplicate = category_of(self.kind) is Category.DUPLICATE
        if is_duplicate and self.related_grid_row is None:
            raise ValueError("duplicate findings need related_grid_row")
        if not is_duplicate and self.related_grid_row is not None:
            raise ValueError("only duplicate findings may set related_grid_row")
        if self.related_grid_row == self.grid_row:
            raise ValueError("a row cannot be a duplicate of itself")
        return self


class AnomalyReport(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: int = ANOMALY_SCHEMA_VERSION
    run_id: str
    anomalies: list[Anomaly] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
