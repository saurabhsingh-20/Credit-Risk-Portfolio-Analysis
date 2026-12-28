#!/usr/bin/env python3
"""Recreate the 50,000-row sample from the pinned public LendingClub mirror."""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.credit_risk_analysis import prepare_sample  # noqa: E402


SOURCE_REVISION = "31bbb0065b971fdbdc1f231647703bb395d84815"
SOURCE_URL = (
    "https://raw.githubusercontent.com/shamaseen/lending-club-loan/"
    f"{SOURCE_REVISION}/lending_club_loan_two.csv"
)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--source",
        type=Path,
        help=(
            "Path to lending_club_loan_two.csv; when omitted, read the pinned "
            "public CSV URL."
        ),
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=ROOT / "data" / "raw" / "loans50k.csv",
        help="Output CSV path (default: data/raw/loans50k.csv).",
    )
    parser.add_argument("--sample-size", type=int, default=50_000)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    source = args.source if args.source else SOURCE_URL
    try:
        sample = prepare_sample(source, args.output, args.sample_size, args.seed)
    except (OSError, ValueError, pd.errors.ParserError) as exc:
        raise SystemExit(
            "Could not recreate the sample. Confirm the source CSV is reachable "
            "or pass --source /path/to/lending_club_loan_two.csv. "
            f"Details: {exc}"
        ) from exc
    print(f"Saved {len(sample):,} rows to {args.output}")
    print(sample["loan_status"].value_counts().to_string())


if __name__ == "__main__":
    main()
