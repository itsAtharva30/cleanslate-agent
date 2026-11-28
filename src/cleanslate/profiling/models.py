"""Pydantic models for the profile of an ingested workbook.

The profile describes columns. It never holds full cell contents: lists of
frequent values and samples have hard caps, and every stored string is short.
"""

from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, NonNegativeInt

PROFILE_SCHEMA_VERSION = 1

# Hard caps, enforced by the types below. Runs may use smaller limits.
MAX_TOP_VALUES = 20
MAX_SAMPLES = 10
MAX_VALUE_CHARS = 100

ShortText = Annotated[str, Field(max_length=MAX_VALUE_CHARS)]


class _ProfileBase(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class ProfileLimits(_ProfileBase):
    """The caps one profiling run used."""

    header_scan_rows: int = Field(default=30, ge=1)
    max_top_values: int = Field(default=10, ge=0, le=MAX_TOP_VALUES)
    max_samples: int = Field(default=5, ge=0, le=MAX_SAMPLES)
    distinct_cap: int = Field(default=1000, ge=1)


class KindCounts(_ProfileBase):
    """How many cells of each value kind a column holds."""

    integer: NonNegativeInt = 0
    floating: NonNegativeInt = 0
    boolean: NonNegativeInt = 0
    date: NonNegativeInt = 0
    text: NonNegativeInt = 0
    empty: NonNegativeInt = 0
    whitespace: NonNegativeInt = 0

    @property
    def total(self) -> int:
        return (
            self.integer
            + self.floating
            + self.boolean
            + self.date
            + self.text
            + self.empty
            + self.whitespace
        )


class NumericSummary(_ProfileBase):
    count: NonNegativeInt
    minimum: float
    maximum: float
    mean: float
    median: float
    q1: float
    q3: float


class DateSummary(_ProfileBase):
    count: NonNegativeInt
    earliest: str
    latest: str


class TextSummary(_ProfileBase):
    count: NonNegativeInt
    min_length: NonNegativeInt
    max_length: NonNegativeInt
    n_edge_whitespace: NonNegativeInt = 0
    n_multi_space: NonNegativeInt = 0
    n_all_upper: NonNegativeInt = 0
    n_all_lower: NonNegativeInt = 0


class FrequentValue(_ProfileBase):
    value: ShortText
    count: NonNegativeInt


class FrequentShape(_ProfileBase):
    shape: ShortText
    count: NonNegativeInt


class DateFormatEvidence(_ProfileBase):
    """One date-like shape, with order evidence for day/month shapes."""

    shape: ShortText
    count: NonNegativeInt
    day_first: NonNegativeInt = 0
    month_first: NonNegativeInt = 0
    ambiguous: NonNegativeInt = 0
    impossible: NonNegativeInt = 0


class LooksLikeSummary(_ProfileBase):
    """Text cells that resemble numbers or dates (the cells stay text)."""

    n_text: NonNegativeInt
    n_number_like: NonNegativeInt = 0
    n_leading_zero: NonNegativeInt = 0
    n_date_like: NonNegativeInt = 0
    date_formats: list[DateFormatEvidence] = Field(
        default_factory=list, max_length=MAX_TOP_VALUES
    )


class ColumnProfile(_ProfileBase):
    position: NonNegativeInt
    name: ShortText
    name_generated: bool = False
    n_values: NonNegativeInt
    kinds: KindCounts
    distinct_count: NonNegativeInt
    distinct_capped: bool = False
    numeric: NumericSummary | None = None
    dates: DateSummary | None = None
    text: TextSummary | None = None
    looks_like: LooksLikeSummary | None = None
    top_values: list[FrequentValue] = Field(
        default_factory=list, max_length=MAX_TOP_VALUES
    )
    top_shapes: list[FrequentShape] = Field(
        default_factory=list, max_length=MAX_TOP_VALUES
    )
    pii_suspect: bool = False
    pii_reasons: list[ShortText] = Field(default_factory=list)
    samples: list[ShortText] = Field(default_factory=list, max_length=MAX_SAMPLES)


class SheetProfile(_ProfileBase):
    name: str
    state: str
    header_row: int | None = None
    first_data_row: int | None = None
    n_data_rows: NonNegativeInt
    n_cols: NonNegativeInt
    duplicate_rows: NonNegativeInt | None = None
    columns: list[ColumnProfile] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)


class WorkbookProfile(_ProfileBase):
    schema_version: int = PROFILE_SCHEMA_VERSION
    run_id: str
    limits: ProfileLimits = Field(default_factory=ProfileLimits)
    sheets: list[SheetProfile] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
