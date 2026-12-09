"""Compare detections with a ground-truth file (evaluation only).

Detectors never import this module and never read the truth file. Findings
are compared by cell: (sheet, grid_row, grid_col), with grid_col None for
row-level findings such as duplicates.
"""

import json
from dataclasses import dataclass
from pathlib import Path

from openpyxl.utils import column_index_from_string

from cleanslate.detection.models import AnomalyReport

Position = tuple[str, int, int | None]

# Truth kind -> detector kind (the table from step 3.2).
TRUTH_TO_KIND = {
    "missing_country": "missing_value",
    "missing_quantity": "missing_value",
    "negative_quantity": "negative_value",
    "invalid_email": "invalid_email",
    "impossible_date": "impossible_date",
    "price_outlier": "outlier_value",
    "exact_duplicate": "exact_duplicate",
    "near_duplicate": "near_duplicate",
    "country_variant": "category_variant",
    "date_format": "date_format",
    "messy_name": "messy_text",
}


def _pos_key(position: Position) -> tuple[str, int, int]:
    sheet, row, col = position
    return (sheet, row, -1 if col is None else col)


def load_truth(path: str | Path) -> dict[str, set[Position]]:
    """Planted problems by detector kind, as 0-based grid positions."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    truth: dict[str, set[Position]] = {}
    for problem in data["problems"]:
        try:
            kind = TRUTH_TO_KIND[problem["kind"]]
        except KeyError as exc:
            raise ValueError(f"unknown truth kind: {problem['kind']}") from exc
        letter = problem["column"]
        col = None if letter is None else column_index_from_string(letter) - 1
        truth.setdefault(kind, set()).add((problem["sheet"], problem["row"] - 1, col))
    return truth


def load_found(path: str | Path) -> dict[str, set[Position]]:
    """Detected cells by kind, read from an anomalies.json file."""
    text = Path(path).read_text(encoding="utf-8")
    report = AnomalyReport.model_validate_json(text)
    found: dict[str, set[Position]] = {}
    for a in report.anomalies:
        found.setdefault(a.kind.value, set()).add((a.sheet, a.grid_row, a.grid_col))
    return found


@dataclass(frozen=True)
class KindResult:
    kind: str
    n_truth: int
    n_found: int
    true_positives: int
    missed: list[Position]
    extra: list[Position]
    precision: float | None
    recall: float | None


def compare(
    truth: dict[str, set[Position]], found: dict[str, set[Position]]
) -> list[KindResult]:
    """One result per kind that appears in the truth or in the findings."""
    results = []
    for kind in sorted(truth.keys() | found.keys()):
        planted = truth.get(kind, set())
        flagged = found.get(kind, set())
        hits = len(planted & flagged)
        results.append(
            KindResult(
                kind=kind,
                n_truth=len(planted),
                n_found=len(flagged),
                true_positives=hits,
                missed=sorted(planted - flagged, key=_pos_key),
                extra=sorted(flagged - planted, key=_pos_key),
                precision=hits / len(flagged) if flagged else None,
                recall=hits / len(planted) if planted else None,
            )
        )
    return results
