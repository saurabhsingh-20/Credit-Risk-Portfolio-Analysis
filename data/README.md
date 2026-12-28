# Dataset

`raw/loans50k.csv` is the 50,000-row sample produced from the public LendingClub data mirror referenced in `scripts/prepare_data.py`. The preparation script selects the same 15 fields as the original project, excludes rows missing grade or revolving utilization, removes exact duplicates across those fields, and samples without replacement using seed 42. It explicitly restricts outcomes to `Fully Paid` and `Charged Off`, so an unresolved outcome cannot silently be treated as a paid loan.

The raw upstream file is not redistributed here. Recreate the sample from the pinned upstream revision with:

```bash
python scripts/prepare_data.py
```

Or download `lending_club_loan_two.csv` yourself and pass its location with `--source`. The source mirror is public, but this project is not affiliated with LendingClub. The sample is historical and contains loan-level financial attributes; use it for this portfolio exercise only.
