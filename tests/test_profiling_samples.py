"""Tests for deterministic, masked samples."""

import os
import random
import subprocess
import sys

from cleanslate.profiling.models import MAX_SAMPLES, MAX_VALUE_CHARS
from cleanslate.profiling.samples import sample_values


def test_default_limit_is_five():
    values = [f"v{i:02d}" for i in range(12)]
    assert len(sample_values(values)) == 5


def test_same_samples_for_any_row_order():
    values = [f"v{i:02d}" for i in range(40)]
    shuffled = values[:]
    random.Random(0).shuffle(shuffled)
    expected = sample_values(values)
    assert sample_values(shuffled) == expected
    assert sample_values(values[::-1]) == expected


def test_samples_are_distinct_and_non_blank():
    values = ["a", "a", "b", None, "  ", "", float("nan")]
    assert sorted(sample_values(values, limit=10)) == ["a", "b"]


def test_limit_zero():
    assert sample_values(["a"], limit=0) == []


def test_limit_is_clamped_to_hard_cap():
    values = [f"v{i:02d}" for i in range(30)]
    assert len(sample_values(values, limit=50)) == MAX_SAMPLES


def test_masked_samples():
    assert sample_values(["Bruno Smith"], mask=True) == ["***** *****"]


def test_masked_samples_are_deduplicated_after_masking():
    names = ["Anna Lee", "Bobo Kim", "Li"]
    assert sorted(sample_values(names, mask=True)) == ["**", "**** ***"]


def test_masked_samples_keep_no_letters_or_digits():
    result = sample_values(["Bruno", "a@b.com", "555"], mask=True)
    assert result
    assert not any(ch.isalnum() for sample in result for ch in sample)


def test_numbers_are_shown_as_text():
    assert sorted(sample_values([5, 5, 2.5])) == ["2.5", "5"]


def test_long_value_is_clipped():
    assert len(sample_values(["x" * 150])[0]) == MAX_VALUE_CHARS


def test_distinct_cap_limits_the_candidates():
    result = sample_values(["a", "b", "c", "d", "e"], distinct_cap=2)
    assert sorted(result) == ["a", "b"]


def _run_with_hash_seed(seed: str) -> str:
    code = (
        "from cleanslate.profiling.samples import sample_values as s; "
        "print(s([f'v{i}' for i in range(30)]))"
    )
    env = {**os.environ, "PYTHONHASHSEED": seed}
    done = subprocess.run(
        [sys.executable, "-c", code],
        env=env,
        capture_output=True,
        text=True,
        check=True,
    )
    return done.stdout


def test_samples_do_not_depend_on_the_python_hash_seed():
    assert _run_with_hash_seed("1") == _run_with_hash_seed("2")
