"""Assemble the profile of one column from the building blocks.

Privacy rule: for a PII-suspect column the profile withholds everything that
quotes cell values (top values, shapes, numeric and date summaries) and masks
the samples. Counts, kinds, lengths and the reasons stay.
"""

from collections.abc import Iterable

from cleanslate.profiling.frequent import top_shapes, top_values
from cleanslate.profiling.kinds import Kind, classify_value
from cleanslate.profiling.lookslike import looks_like
from cleanslate.profiling.models import MAX_VALUE_CHARS, ColumnProfile, ProfileLimits
from cleanslate.profiling.pii import detect_pii
from cleanslate.profiling.samples import sample_values
from cleanslate.profiling.stats import column_counts
from cleanslate.profiling.summaries import date_summary, numeric_summary
from cleanslate.profiling.textstats import text_summary


def column_name(header_cell: object, position: int) -> tuple[str, bool]:
    """Name a column from its header cell; generate a name if it is blank.

    Returns (name, name_generated). Generated names count from 1, like
    Excel's column order: column_1, column_2, ...
    """
    if classify_value(header_cell) in (Kind.EMPTY, Kind.WHITESPACE):
        return f"column_{position + 1}", True
    return str(header_cell).strip()[:MAX_VALUE_CHARS], False


def profile_column(
    position: int,
    header_cell: object,
    values: Iterable[object],
    limits: ProfileLimits | None = None,
) -> ColumnProfile:
    """Profile one column. See the module docstring for the privacy rule."""
    if limits is None:
        limits = ProfileLimits()
    cells = list(values)
    name, generated = column_name(header_cell, position)
    counts = column_counts(cells, distinct_cap=limits.distinct_cap)
    pii = detect_pii(name, cells)

    if pii.suspect:
        numeric = dates = None
        frequent_values = []
        frequent_shapes = []
    else:
        numeric = numeric_summary(cells)
        dates = date_summary(cells)
        frequent_values = top_values(
            cells, limit=limits.max_top_values, distinct_cap=limits.distinct_cap
        )
        frequent_shapes = top_shapes(
            cells, limit=limits.max_top_values, distinct_cap=limits.distinct_cap
        )

    return ColumnProfile(
        position=position,
        name=name,
        name_generated=generated,
        n_values=counts.n_values,
        kinds=counts.kinds,
        distinct_count=counts.distinct_count,
        distinct_capped=counts.distinct_capped,
        numeric=numeric,
        dates=dates,
        text=text_summary(cells),
        looks_like=looks_like(cells),
        top_values=frequent_values,
        top_shapes=frequent_shapes,
        pii_suspect=pii.suspect,
        pii_reasons=pii.reasons,
        samples=sample_values(
            cells,
            limit=limits.max_samples,
            mask=pii.suspect,
            distinct_cap=limits.distinct_cap,
        ),
    )
