# Executive summary

## Purpose and scope

This descriptive portfolio review compares simple historical prioritisation rules on **50,000 resolved LendingClub loans**. The target is a recorded charge-off; the dataset is an observational sample of issued loans, not a forward-looking underwriting test. Each row represents a loan, and borrowers may appear more than once.

## Portfolio snapshot

- **Loans:** 50,000
- **Fully paid:** 40,346
- **Charged off:** 9,654
- **Observed charge-off rate:** 19.31%
- **Original principal represented:** $703,407,500

Original principal is not a loss measure. Recoveries, outstanding balances, cash flows, and operating costs are not available, so this analysis does not estimate expected loss, profitability, or financial benefit.

## Findings

- Charge-off rates vary by assigned grade. The highest observed grade-level rate is **G (47.92%)**; use the group counts alongside rates because small segments can be volatile.
- At a review capacity of 10% (5,000 loans), the weak-grade ranking identifies **1,944** historical charge-offs (20.14% capture; 38.88% precision). The high-utilization ranking identifies **1,210** (12.53% capture; 24.20% precision).
- These queues are not mutually exclusive and the gap is a historical ranking comparison, not prevented defaults. The grade queue also includes **3,056 fully paid loans** at this capacity.
- Observed charge-off rates are highest in the **30+ DTI band (31.78%)** and **90%+ utilization band (25.35%)** in this sample. These are associations, not causal effects.
- At 10% capacity, illustrative grade/utilization blend weights produced capture from **12.53%** (grade weight 0%) to **20.14%** (grade weight 100%). These weights are sensitivity scenarios, not calibrated or optimized policy parameters.
- Across ten row-order seeds, the grade-minus-utilization difference ranged from **714** to **754** charge-offs found at 10% capacity. This is a tie-order check within the same sample, not a confidence interval or independent validation.

## Practical interpretation

For a historical triage exercise, grade was the stronger single ranking signal at 10% capacity in this sample. A risk team should treat that as a hypothesis for a time-based out-of-sample test, not as a deployment recommendation. Before operational use, test later vintages, evaluate review costs and fairness, confirm data definitions, and assess whether any intervention can change outcomes.

## Limitations

The sample is selected from one historical public LendingClub data mirror and includes only resolved loan outcomes. There is no rejected-applicant population, exposure-at-default, loss-given-default, recovery, or review-cost data. Multiple loans can belong to a borrower, and the analysis does not adjust for confounding, estimate uncertainty, or establish that a ranking rule causes lower losses.

The tables and charts in `reports/` are generated from `data/raw/loans50k.csv` by `scripts/run_analysis.py`.
