#!/usr/bin/env python3
"""Run the analysis and regenerate the committed report tables and figures."""

from __future__ import annotations

from pathlib import Path
import sys

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.credit_risk_analysis import (  # noqa: E402
    enrich_data,
    evaluate_strategies,
    evaluate_tie_sensitivity,
    evaluate_weight_sensitivity,
    grouped_outcomes,
    load_and_validate,
    make_charts,
)


DATA_PATH = ROOT / "data" / "raw" / "loans50k.csv"
TABLE_DIR = ROOT / "reports" / "tables"
FIGURE_DIR = ROOT / "reports" / "figures"
SUMMARY_PATH = ROOT / "docs" / "executive_summary.md"


def main() -> None:
    if not DATA_PATH.exists():
        raise SystemExit(
            f"Dataset not found at {DATA_PATH}. Run scripts/prepare_data.py first."
        )
    TABLE_DIR.mkdir(parents=True, exist_ok=True)
    loans = enrich_data(load_and_validate(DATA_PATH))
    count = len(loans)
    charge_offs = int(loans["charged_off"].sum())
    baseline_rate = loans["charged_off"].mean()

    grade = grouped_outcomes(loans, "grade")
    grade["average_interest_pct"] = loans.groupby("grade", observed=True)["int_rate"].mean().values
    dti = grouped_outcomes(loans, "dti_band")
    utilization = grouped_outcomes(loans, "utilization_band")
    by_year = grouped_outcomes(loans, "issue_year")
    by_term = grouped_outcomes(loans, "term_months")
    status_counts = loans["loan_status"].value_counts().rename_axis("loan_status").reset_index(name="loans")
    interest_by_status = (
        loans.groupby("loan_status", observed=True)["int_rate"]
        .mean()
        .rename("average_interest_rate_pct")
        .reset_index()
    )
    strategies = evaluate_strategies(loans)
    weights = evaluate_weight_sensitivity(loans)
    ties = evaluate_tie_sensitivity(loans)

    grade.to_csv(TABLE_DIR / "chargeoff_by_grade.csv", index=False)
    dti.to_csv(TABLE_DIR / "chargeoff_by_dti.csv", index=False)
    utilization.to_csv(TABLE_DIR / "chargeoff_by_utilization.csv", index=False)
    by_year.to_csv(TABLE_DIR / "chargeoff_by_issue_year.csv", index=False)
    by_term.to_csv(TABLE_DIR / "chargeoff_by_term.csv", index=False)
    status_counts.to_csv(TABLE_DIR / "loan_status_counts.csv", index=False)
    interest_by_status.to_csv(TABLE_DIR / "average_interest_by_status.csv", index=False)
    strategies.to_csv(TABLE_DIR / "review_strategy_comparison.csv", index=False)
    weights.to_csv(TABLE_DIR / "risk_weight_sensitivity.csv", index=False)
    ties.to_csv(TABLE_DIR / "tie_order_sensitivity.csv", index=False)

    missing = loans[list(loans.columns)].isna().sum()
    baseline = pd.DataFrame(
        [
            {
                "loans": count,
                "charge_offs": charge_offs,
                "fully_paid": count - charge_offs,
                "charge_off_rate_pct": 100 * baseline_rate,
                "original_principal_usd": loans["loan_amnt"].sum(),
                "missing_cells": int(missing.sum()),
            }
        ]
    )
    baseline.to_csv(TABLE_DIR / "portfolio_baseline.csv", index=False)
    missing.rename("missing_values").to_csv(TABLE_DIR / "data_quality.csv", header=True)

    figures = make_charts(grade, dti, utilization, strategies, weights, loans, FIGURE_DIR)
    at_ten = strategies.loc[strategies["capacity_pct"].eq(10)].set_index("rule")
    weak = at_ten.loc["Weak grade"]
    util = at_ten.loc["High utilization"]
    tied_summary = ties["difference"].agg(["min", "mean", "max"])
    grade_rate = grade.set_index("grade")["charge_off_rate_pct"]
    worst_dti = dti.loc[dti["charge_off_rate_pct"].idxmax()]
    worst_util = utilization.loc[utilization["charge_off_rate_pct"].idxmax()]
    sensitivity_at_ten = weights.loc[weights["capacity_pct"].eq(10)]
    best_capture = sensitivity_at_ten.loc[sensitivity_at_ten["capture_pct"].idxmax()]
    worst_capture = sensitivity_at_ten.loc[sensitivity_at_ten["capture_pct"].idxmin()]

    summary = f"""# Executive summary

## Purpose and scope

This descriptive portfolio review compares simple historical prioritisation rules on **{count:,} resolved LendingClub loans**. The target is a recorded charge-off; the dataset is an observational sample of issued loans, not a forward-looking underwriting test. Each row represents a loan, and borrowers may appear more than once.

## Portfolio snapshot

- **Loans:** {count:,}
- **Fully paid:** {count - charge_offs:,}
- **Charged off:** {charge_offs:,}
- **Observed charge-off rate:** {baseline_rate:.2%}
- **Original principal represented:** ${loans["loan_amnt"].sum():,.0f}

Original principal is not a loss measure. Recoveries, outstanding balances, cash flows, and operating costs are not available, so this analysis does not estimate expected loss, profitability, or financial benefit.

## Findings

- Charge-off rates vary by assigned grade. The highest observed grade-level rate is **{grade_rate.idxmax()} ({grade_rate.max():.2f}%)**; use the group counts alongside rates because small segments can be volatile.
- At a review capacity of 10% ({int(weak["reviews"]):,} loans), the weak-grade ranking identifies **{int(weak["charge_offs_found"]):,}** historical charge-offs ({weak["capture_pct"]:.2f}% capture; {weak["precision_pct"]:.2f}% precision). The high-utilization ranking identifies **{int(util["charge_offs_found"]):,}** ({util["capture_pct"]:.2f}% capture; {util["precision_pct"]:.2f}% precision).
- These queues are not mutually exclusive and the gap is a historical ranking comparison, not prevented defaults. The grade queue also includes **{int(weak["fully_paid_reviewed"]):,} fully paid loans** at this capacity.
- Observed charge-off rates are highest in the **{worst_dti["dti_band"]} DTI band ({worst_dti["charge_off_rate_pct"]:.2f}%)** and **{worst_util["utilization_band"]} utilization band ({worst_util["charge_off_rate_pct"]:.2f}%)** in this sample. These are associations, not causal effects.
- At 10% capacity, illustrative grade/utilization blend weights produced capture from **{worst_capture["capture_pct"]:.2f}%** (grade weight {int(worst_capture["grade_weight_pct"])}%) to **{best_capture["capture_pct"]:.2f}%** (grade weight {int(best_capture["grade_weight_pct"])}%). These weights are sensitivity scenarios, not calibrated or optimized policy parameters.
- Across ten row-order seeds, the grade-minus-utilization difference ranged from **{int(tied_summary["min"]):,}** to **{int(tied_summary["max"]):,}** charge-offs found at 10% capacity. This is a tie-order check within the same sample, not a confidence interval or independent validation.

## Practical interpretation

For a historical triage exercise, grade was the stronger single ranking signal at 10% capacity in this sample. A risk team should treat that as a hypothesis for a time-based out-of-sample test, not as a deployment recommendation. Before operational use, test later vintages, evaluate review costs and fairness, confirm data definitions, and assess whether any intervention can change outcomes.

## Limitations

The sample is selected from one historical public LendingClub data mirror and includes only resolved loan outcomes. There is no rejected-applicant population, exposure-at-default, loss-given-default, recovery, or review-cost data. Multiple loans can belong to a borrower, and the analysis does not adjust for confounding, estimate uncertainty, or establish that a ranking rule causes lower losses.

The tables and charts in `reports/` are generated from `data/raw/loans50k.csv` by `scripts/run_analysis.py`.
"""
    SUMMARY_PATH.write_text(summary, encoding="utf-8")
    print(f"Analyzed {count:,} loans ({charge_offs:,} charge-offs, {baseline_rate:.2%}).")
    print(f"Reports: {TABLE_DIR.relative_to(ROOT)} and {FIGURE_DIR.relative_to(ROOT)}")
    print(f"Executive summary: {SUMMARY_PATH.relative_to(ROOT)}")
    print(f"Generated {len(figures)} figures.")


if __name__ == "__main__":
    main()
