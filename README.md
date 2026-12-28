# Credit Risk Portfolio Analysis

An intermediate-level portfolio project analyzing **50,000 historical LendingClub loans** with Python, SQLite, and Power BI guidance. It compares two transparent triage rules—prioritizing weaker loan grades versus higher revolving utilization—at equal review capacities.

> **Scope:** This is a retrospective, descriptive analysis of issued loans with resolved outcomes. A charge-off identified in a ranked queue is not a prevented default. The project does not estimate financial impact, expected loss, profitability, or causal effects.

## Executive snapshot

The sample contains 9,654 charged-off loans and 40,346 fully paid loans, for an observed charge-off rate of **19.31%**. Original principal in the sample totals **$703.4 million**; that is not a loss estimate.

At 10% review capacity (5,000 loans), the weak-grade ranking found 1,944 historical charge-offs (20.14% capture, 38.88% precision), while the high-utilization ranking found 1,210 (12.53% capture, 24.20% precision). The grade queue also included 3,056 fully paid loans. The queues may overlap, and these retrospective counts do not represent actual reviews or prevented charge-offs.

### Observed rate by grade

![Observed charge-off rate by LendingClub grade](reports/figures/chargeoff_by_grade.png)

Grade G has the highest observed rate (47.92%) among 361 loans; grade C contributes the most charge-offs (2,864). Segment rates should be read with their counts.

### Outcome and original principal distributions

![Resolved loan outcome distribution](reports/figures/loan_status_distribution.png)

![Original loan amount distribution](reports/figures/loan_amount_distribution.png)

These are sample counts and original principal amounts, not exposure-at-default or net loss.

### Debt-to-income segments

![Observed charge-off rate by DTI band](reports/figures/chargeoff_by_dti.png)

The 30+ DTI segment has the highest observed rate (31.78%) in this sample. The comparison is an association and is not adjusted for other borrower or loan characteristics.

### Revolving utilization segments

![Observed charge-off rate by utilization band](reports/figures/chargeoff_by_utilization.png)

The 90%+ utilization segment has the highest observed rate (25.35%). This does not establish that reducing utilization would prevent charge-off.

### Issue-year view

![Observed charge-off rate by issue year](reports/figures/chargeoff_by_issue_year.png)

Vintages can differ in seasoning and market conditions; this descriptive view should not be read as a causal trend.

### Review-capacity comparison

![Historical charge-off capture at equal review capacities](reports/figures/strategy_capacity_comparison.png)

At all three measured capacities (5%, 10%, and 20%), weak-grade ranking finds more historical charge-offs than high-utilization ranking in this sample. Test later vintages before treating that pattern as generalizable.

### Risk-weight sensitivity

![Capture sensitivity to grade and utilization ranking weights](reports/figures/weight_sensitivity.png)

Illustrative grade/utilization blend weights show how capture changes with the chosen ranking rule. The weights are not calibrated or optimized policy parameters.

## Repository contents

```text
data/
  README.md
  raw/loans50k.csv
docs/
  executive_summary.md
  interview_questions.md
  power_bi_guide.md
notebooks/
  credit_risk_analysis.ipynb
reports/
  figures/
  tables/
scripts/
  prepare_data.py
  run_analysis.py
sql/
  business_queries.sql
  README.md
src/
  credit_risk_analysis.py
tests/
  test_analysis.py
```

## Reproduce the analysis

Python 3.10 or later is recommended.

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
python -m pip install -r requirements.txt
python scripts/run_analysis.py
```

The selected 50,000-row sample is included at `data/raw/loans50k.csv`. To regenerate it from the pinned public source revision:

```bash
python scripts/prepare_data.py
python scripts/run_analysis.py
```

If the upstream download is unavailable, download `lending_club_loan_two.csv` from the source repository and pass its location:

```bash
python scripts/prepare_data.py --source /path/to/lending_club_loan_two.csv
```

Open `notebooks/credit_risk_analysis.ipynb` in JupyterLab to run the documented walkthrough. The analysis script recreates tables in `reports/tables/`, the banking-palette charts in `reports/figures/`, and the executive summary in `docs/`.

## Analysis and definitions

- **Unit:** one loan; a borrower may have multiple loans.
- **Outcome:** `Charged Off` = 1 and `Fully Paid` = 0. The sample contains resolved outcomes only.
- **Precision:** historical charge-offs found / loans reviewed.
- **Capture:** historical charge-offs found / all charge-offs in the sample.
- **Lift:** queue precision / portfolio charge-off rate.
- **Capacity:** share of the 50,000 loans selected after descending ranking.
- **Tie handling:** a fixed-seed shuffle gives reproducible row order for the Python rankings. SQL orders by all available sample fields for deterministic tie-breaking, so its boundary ties can differ from the notebook.
- **Risk sensitivity:** blends normalized grade risk and utilization percentile at illustrative weights of 0%–100%; no weights are optimized.

## Portfolio materials

- [Executive summary](docs/executive_summary.md)
- [Power BI dashboard development guide with DAX measures](docs/power_bi_guide.md)
- [30 project-specific interview questions and answers](docs/interview_questions.md)
- [12 SQLite business queries](sql/business_queries.sql)

## Validation

Run the focused automated tests with:

```bash
pytest -q
```

The checks cover sample preparation, resolved-outcome validation, derived fields, queue metrics, and weight-sensitivity endpoints. The notebook and SQL queries are also validated against the included sample.

## Data source and limitations

The sample is reproducibly prepared from the public [LendingClub data mirror](https://github.com/shamaseen/lending-club-loan), with the source revision recorded in `scripts/prepare_data.py`. The preparation script selects 15 fields, filters missing grade or utilization, removes exact duplicate rows, and samples without replacement using seed 42. The dataset is historical and includes loan-level financial attributes; see [data/README.md](data/README.md).

The data excludes rejected applications and does not provide borrower identifiers, exposure at default, recoveries, outstanding balances, review costs, or intervention outcomes. Issue vintages may have different seasoning. Rates are unadjusted descriptive associations—not predictive model performance, realized loss, causality, or evidence of savings.
