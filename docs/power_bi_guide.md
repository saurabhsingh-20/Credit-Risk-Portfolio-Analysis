# Power BI dashboard development guide

## 1. Dashboard purpose

Build a compact monitoring view for this resolved-loan sample. The dashboard should help a reviewer compare portfolio composition and **observed** charge-off patterns. It is not an underwriting score, loss forecast, or evidence that a specific intervention prevents charge-offs.

## 2. Load and prepare the data

1. In Power BI Desktop, select **Get data → Text/CSV** and load `data/raw/loans50k.csv`.
2. In Power Query, confirm one row represents one loan and retain the original fields. Set `loan_amnt`, `installment`, `annual_inc`, and `revol_bal` as decimal/currency values; set `int_rate`, `dti`, and `revol_util` as decimal percentages (for example, 12.5 means 12.5%, not 0.125).
3. Set `issue_d` to text before parsing it with the `MMM-yyyy` format, then create `Issue Date` and `Issue Year`. Convert `term` into an integer `Term Months` column. Trim whitespace in category fields and check for nulls.
4. Add a whole-number `Charged Off Flag`: 1 when `loan_status` equals `Charged Off`, otherwise 0. Do not treat unresolved statuses as paid if adapting this guide to another source.
5. Add a stable key only if a genuine unique loan identifier is available. The supplied 15-column sample has no loan ID, and identical attribute combinations need not uniquely identify a borrower or loan.
6. Load the table as `Loans`. Keep transformations visible and document any exclusions.

## 3. Suggested report layout

### Portfolio overview

- KPI cards: loan count, original principal, fully paid count, charged-off count, observed charge-off rate.
- Column chart: loan count and charge-off rate by grade; use separate axes or separate visuals.
- Trend chart: count and rate by issue year. Label the outcome as historical and note that vintages differ in seasoning.
- Slicers: issue year, term, grade, purpose.

### Risk segments

- Bar charts: charge-off rate by DTI band and utilization band.
- Matrix: grade/sub-grade by loan count, charge-off count, and charge-off rate.
- Show counts next to rates. Suppress or visually flag small groups rather than presenting their rates as stable.

### Review strategy comparison

- Line chart: charge-off capture by review capacity for weak-grade and high-utilization rules.
- Table: reviews, historical charge-offs found, fully paid loans reviewed, precision, and capture.
- Explain overlap between queues and state clearly that a charge-off found is a retrospective label, not a prevented event.

## 4. Core DAX measures

The expressions below assume the imported table is named `Loans`. The flag is derived in Power Query or in the data model.

```DAX
Total Loans =
COUNTROWS ( Loans )

Original Principal =
SUM ( Loans[loan_amnt] )

Charged-off Loans =
CALCULATE (
    [Total Loans],
    Loans[loan_status] = "Charged Off"
)

Fully-paid Loans =
CALCULATE (
    [Total Loans],
    Loans[loan_status] = "Fully Paid"
)

Observed Charge-off Rate =
DIVIDE ( [Charged-off Loans], [Total Loans] )

Average Original Loan Amount =
AVERAGE ( Loans[loan_amnt] )

Average DTI (%) =
DIVIDE ( AVERAGE ( Loans[dti] ), 100 )

Average Revolving Utilization (%) =
DIVIDE ( AVERAGE ( Loans[revol_util] ), 100 )

Average Interest Rate (%) =
DIVIDE ( AVERAGE ( Loans[int_rate] ), 100 )

Charge-off Contribution (%) =
DIVIDE (
    [Charged-off Loans],
    CALCULATE ( [Charged-off Loans], REMOVEFILTERS ( Loans[grade] ) )
)
```

Format rates as percentages and principal as currency. The source stores DTI, utilization, and interest rates as percentage values (for example, 12.5); divide those measures by 100 before applying Power BI's percentage format. `Original Principal` is the amount initially borrowed, not outstanding exposure or net credit loss. `Charge-off Contribution (%)` is intended for a visual grouped by grade; when grouping by another dimension, remove that dimension's filter instead.

## 5. QA and delivery checklist

- Verify `Total Loans` equals the imported row count and `Charged-off Loans + Fully-paid Loans = Total Loans`.
- Compare total principal and charge-off rates to `reports/tables/portfolio_baseline.csv`.
- Confirm filters update numerators and denominators consistently; use `DIVIDE` to handle empty filter contexts.
- Make units explicit (percentage points vs. proportions) and display the selected sample size.
- Add a visible source/date note, observational limitations, and a reminder that historical charge-off flags do not measure losses or intervention impact.
- Do not publish borrower-level data in dashboard screenshots or exports.
