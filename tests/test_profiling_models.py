"""Tests for the profile models and their privacy caps."""

import pytest
from pydantic import ValidationError

from cleanslate.profiling.models import (
    MAX_SAMPLES,
    MAX_TOP_VALUES,
    MAX_VALUE_CHARS,
    ColumnProfile,
    FrequentValue,
    KindCounts,
    ProfileLimits,
    SheetProfile,
    WorkbookProfile,
)


def make_column(**overrides) -> ColumnProfile:
    fields = {
        "position": 0,
        "name": "order_id",
        "n_values": 3,
        "kinds": KindCounts(text=3),
        "distinct_count": 3,
    }
    fields.update(overrides)
    return ColumnProfile(**fields)


def test_kind_counts_default_to_zero_and_total():
    assert KindCounts().total == 0
    assert KindCounts(integer=2, text=3, empty=1).total == 6


def test_workbook_profile_round_trips_through_json():
    sheet = SheetProfile(
        name="Orders",
        state="visible",
        header_row=2,
        first_data_row=3,
        n_data_rows=3,
        n_cols=1,
        columns=[make_column(samples=["0001", "0002"])],
    )
    profile = WorkbookProfile(run_id="run1", sheets=[sheet])
    again = WorkbookProfile.model_validate_json(profile.model_dump_json())
    assert again == profile


def test_unknown_fields_are_rejected():
    with pytest.raises(ValidationError):
        make_column(surprise=1)


def test_negative_counts_are_rejected():
    with pytest.raises(ValidationError):
        KindCounts(text=-1)


def test_profiles_are_frozen():
    column = make_column()
    with pytest.raises(ValidationError):
        column.name = "other"


def test_too_many_samples_are_rejected():
    with pytest.raises(ValidationError):
        make_column(samples=["a"] * (MAX_SAMPLES + 1))


def test_overlong_sample_is_rejected():
    with pytest.raises(ValidationError):
        make_column(samples=["x" * (MAX_VALUE_CHARS + 1)])


def test_too_many_top_values_are_rejected():
    values = [FrequentValue(value="a", count=1)] * (MAX_TOP_VALUES + 1)
    with pytest.raises(ValidationError):
        make_column(top_values=values)


def test_limits_cannot_exceed_hard_caps():
    with pytest.raises(ValidationError):
        ProfileLimits(max_samples=MAX_SAMPLES + 1)


def test_schema_version_defaults_to_one():
    assert WorkbookProfile(run_id="run1").schema_version == 1
