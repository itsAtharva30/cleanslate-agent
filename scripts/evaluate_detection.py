"""Compare a run's anomalies.json with a ground-truth file.

python scripts/evaluate_detection.py <run-folder> [truth.json]
"""

import argparse
import sys
from pathlib import Path

from cleanslate.detection.evaluate import compare, load_found, load_truth
from cleanslate.detection.runner import ANOMALIES_FILENAME
from cleanslate.detection.table import excel_ref

DEFAULT_TRUTH = Path("data/samples/messy_orders.truth.json")

# Known, documented gaps. Printed next to the numbers, never used to hide them.
NOTES = {
    ("category_variant", "missed"): (
        "country codes such as JP and IN need a lookup list (backlog)"
    ),
    ("messy_text", "extra"): (
        "near-duplicate customers also have messy text; "
        "the truth file lists them as near_duplicate"
    ),
}


def _fmt(value: float | None) -> str:
    return "n/a" if value is None else f"{value:.2f}"


def _refs(positions) -> str:
    return ", ".join(f"{s}!{excel_ref(r, c)}" for s, r, c in positions)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("run_dir", type=Path)
    parser.add_argument("truth", type=Path, nargs="?", default=DEFAULT_TRUTH)
    args = parser.parse_args()

    anomalies_path = args.run_dir / ANOMALIES_FILENAME
    if not anomalies_path.is_file():
        print(f"error: {anomalies_path} not found; run 'detect' first", file=sys.stderr)
        return 1

    results = compare(load_truth(args.truth), load_found(anomalies_path))
    for r in results:
        print(
            f"{r.kind:<18} truth {r.n_truth:>3}  found {r.n_found:>3}  "
            f"correct {r.true_positives:>3}  "
            f"precision {_fmt(r.precision)}  recall {_fmt(r.recall)}"
        )
        for label, positions in (("missed", r.missed), ("extra", r.extra)):
            if not positions:
                continue
            print(f"    {label}: {_refs(positions)}")
            note = NOTES.get((r.kind, label))
            if note:
                print(f"    note: {note}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
