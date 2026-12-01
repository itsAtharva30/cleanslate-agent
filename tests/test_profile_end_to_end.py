"""End-to-end: generate a messy sample, ingest it, profile it, and check the
profile against the generator's ground-truth file.

Everything runs in temporary folders; the real data/ folder is never touched.
"""

import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from cleanslate.hashing import sha256_file
from cleanslate.ingest import ingest
from cleanslate.profiling.runner import profile_run

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "make_messy_sample.py"


@pytest.fixture(scope="module")
def gen():
    spec = importlib.util.spec_from_file_location("make_messy_sample", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def pipeline(gen, tmp_path_factory):
    xlsx_path, truth_path = gen.write_sample(tmp_path_factory.mktemp("sample"))
    sha_before = sha256_file(xlsx_path)
    result = ingest(xlsx_path, tmp_path_factory.mktemp("runs"))
    out = profile_run(result.run_dir)
    truth = json.loads(truth_path.read_text(encoding="utf-8"))
    return SimpleNamespace(
        truth=truth,
        rows=gen.generate(gen.DEFAULT_SEED)[0],
        manifest=result.manifest,
        profile=out.profile,
        profile_text=out.profile_path.read_text(encoding="utf-8"),
        xlsx_path=xlsx_path,
        sha_before=sha_before,
    )


def planted(truth, kind):
    return [p for p in truth["problems"] if p["kind"] == kind]


def orders_sheet(p):
    return next(s for s in p.profile.sheets if s.name == p.truth["sheet"])


def column(p, name):
    return next(c for c in orders_sheet(p).columns if c.name == name)


def test_table_position_matches_truth(pipeline):
    orders = orders_sheet(pipeline)
    truth = pipeline.truth
    # The truth uses Excel's 1-based rows; the profile uses 0-based positions.
    assert orders.header_row == truth["header_row"] - 1
    assert orders.first_data_row == truth["first_data_row"] - 1
    assert orders.n_data_rows == truth["n_data_rows"]
    assert [c.name for c in orders.columns] == truth["columns"]


def test_sheets_and_states(pipeline):
    states = {s.name: s.state for s in pipeline.profile.sheets}
    assert list(states) == ["Orders", "Summary", "Lookup"]
    assert states["Orders"] == "visible"
    for name in pipeline.truth["structural_hazards"]["hidden_sheets"]:
        assert states[name] == "hidden"


def test_structural_hazards_are_reported(pipeline):
    warnings = pipeline.profile.warnings
    assert warnings == pipeline.manifest.warnings
    assert any("Merged cells in 'Orders'" in w for w in warnings)
    assert any("Formulas in 'Summary': 2 cell(s)" in w for w in warnings)
    assert any("Hidden sheet: 'Lookup'" in w for w in warnings)


def test_zero_padded_ids_are_seen(pipeline):
    order_id = column(pipeline, "order_id")
    assert order_id.looks_like.n_leading_zero == pipeline.truth["n_data_rows"]


def test_duplicates_match_truth(pipeline):
    truth = pipeline.truth
    exact = len(planted(truth, "exact_duplicate"))
    near = len(planted(truth, "near_duplicate"))
    assert orders_sheet(pipeline).duplicate_rows == exact
    # Every duplicate (exact or near) repeats an earlier order_id.
    order_id = column(pipeline, "order_id")
    assert order_id.distinct_count == truth["n_data_rows"] - exact - near


def test_missing_values_match_blue_problems(pipeline):
    truth = pipeline.truth
    country = column(pipeline, "country")
    quantity = column(pipeline, "quantity")
    assert country.kinds.empty == len(planted(truth, "missing_country"))
    assert quantity.kinds.empty == len(planted(truth, "missing_quantity"))


def test_invalid_emails_show_in_the_email_like_count(pipeline):
    n = pipeline.truth["n_data_rows"]
    invalid = len(planted(pipeline.truth, "invalid_email"))
    email = column(pipeline, "email")
    assert f"values: email-like ({n - invalid}/{n})" in email.pii_reasons


def test_date_formats_match_truth(pipeline):
    n = pipeline.truth["n_data_rows"]
    other = len(planted(pipeline.truth, "date_format"))
    formats = column(pipeline, "order_date").looks_like.date_formats
    shapes = {f.shape: f.count for f in formats}
    # impossible_date cells keep a valid date shape: calendar checks are Stage 3.
    assert shapes == {"9999-99-99": n - other, "99/99/9999": other}


def test_country_spelling_variants_are_visible(pipeline):
    variants = [p["value"] for p in planted(pipeline.truth, "country_variant")]
    text = column(pipeline, "country").text
    assert text.n_edge_whitespace == sum(1 for v in variants if v != v.strip())
    assert text.n_all_upper == sum(1 for v in variants if v.isupper())
    assert text.n_all_lower == sum(1 for v in variants if v.islower())


def test_numeric_extremes_expose_outliers_and_negatives(pipeline):
    truth = pipeline.truth
    price = column(pipeline, "unit_price").numeric
    outliers = [float(p["value"]) for p in planted(truth, "price_outlier")]
    assert price.maximum >= max(outliers)
    assert price.maximum > 10 * price.q3
    quantity = column(pipeline, "quantity").numeric
    negatives = [float(p["value"]) for p in planted(truth, "negative_quantity")]
    assert quantity.minimum < 0
    assert quantity.minimum <= min(negatives)


def test_profile_contains_no_pii_or_title(pipeline, gen):
    text = pipeline.profile_text
    for name in ("customer", "email"):
        for row in pipeline.rows:
            value = row[gen.IX[name]]
            if isinstance(value, str) and value.strip():
                assert value.strip() not in text
    assert "Q4 Orders Export" not in text


def test_original_workbook_is_untouched_by_the_pipeline(pipeline):
    assert sha256_file(pipeline.xlsx_path) == pipeline.sha_before
    assert pipeline.manifest.original_sha256_after == pipeline.sha_before
