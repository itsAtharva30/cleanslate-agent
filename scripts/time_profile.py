"""Time the ingest and profile steps on a large synthetic workbook.

    python scripts/time_profile.py
    python scripts/time_profile.py --rows 10000

Everything happens in a temporary folder that is deleted afterwards. The numbers
depend on this machine: compare runs made on the same machine only.
"""

import argparse
import random
import tempfile
import time
from pathlib import Path

from openpyxl import Workbook

from cleanslate.ingest import ingest
from cleanslate.profiling.runner import profile_run

COLUMNS = [
    "order_id",
    "customer",
    "email",
    "country",
    "order_date",
    "quantity",
    "unit_price",
]
COUNTRIES = ["Brazil", "India", "Japan", "Germany", "United States"]
FIRST_NAMES = ["Ana", "Bruno", "Chen", "Dara", "Elif", "Farid", "Gita", "Hugo"]
LAST_NAMES = ["Smith", "Rossi", "Kim", "Silva", "Novak", "Okafor", "Tanaka", "Weber"]
BLANK_RATE = 0.02


def build_workbook(path: Path, n_rows: int, seed: int) -> None:
    """Write a messy-looking Orders sheet with n_rows data rows."""
    rng = random.Random(seed)
    wb = Workbook(write_only=True)
    ws = wb.create_sheet("Orders")
    ws.append(["Synthetic timing sample"])
    ws.append([])
    ws.append(COLUMNS)
    for i in range(1, n_rows + 1):
        first = rng.choice(FIRST_NAMES)
        last = rng.choice(LAST_NAMES)
        month = rng.randint(1, 12)
        day = rng.randint(1, 28)
        country = rng.choice(COUNTRIES) if rng.random() > BLANK_RATE else None
        quantity = rng.randint(1, 20) if rng.random() > BLANK_RATE else None
        ws.append(
            [
                f"{i:06d}",
                f"{first} {last}",
                f"{first}.{last}{i}@example.com".lower(),
                country,
                f"2026-{month:02d}-{day:02d}",
                quantity,
                round(rng.uniform(5, 500), 2),
            ]
        )
    wb.save(path)


def timed(label, func, *args):
    start = time.perf_counter()
    result = func(*args)
    print(f"{label:<20}{time.perf_counter() - start:8.2f} s")
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Time ingest and profile.")
    parser.add_argument("--rows", type=int, default=50_000, help="data rows")
    parser.add_argument("--seed", type=int, default=7, help="random seed")
    args = parser.parse_args(argv)

    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        source = root / "timing_sample.xlsx"
        print(f"Rows: {args.rows}, columns: {len(COLUMNS)}")
        timed("build workbook", build_workbook, source, args.rows, args.seed)
        print(f"{'file size':<20}{source.stat().st_size / 1e6:8.2f} MB")
        result = timed("ingest (stage 1)", ingest, source, root / "runs")
        out = timed("profile (stage 2)", profile_run, result.run_dir)
        orders = out.profile.sheets[0]
        print(f"data rows {orders.n_data_rows}, duplicate rows {orders.duplicate_rows}")
        for column in orders.columns:
            print(
                f"  {column.name:<12} distinct {column.distinct_count:>5} "
                f"capped {column.distinct_capped}"
            )
        print(f"profile.json size   {out.profile_path.stat().st_size / 1e3:8.1f} KB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
