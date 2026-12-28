# Credit Risk Analyst interview preparation

These questions and answers refer to this project. The project is descriptive and uses a retrospective sample; do not present its results as causal, predictive, or financial impact.

## Portfolio and credit-risk fundamentals

### 1. What does a charge-off mean in this analysis?

It is the recorded `Charged Off` loan status in the source dataset. It is an outcome label for this retrospective analysis, not a measure of the exact loss amount. Recoveries, remaining balances, and cash flows are not provided.

### 2. What is the unit of analysis?

One row represents one loan. A borrower may have multiple loans, but the sample does not include a borrower identifier, so I cannot deduplicate or aggregate borrowers reliably. That also means observations may not be independent at borrower level.

### 3. How do you calculate the portfolio charge-off rate?

Divide the number of loans labeled `Charged Off` by the total number of loans with resolved outcomes. In the code, `charged_off` is 1 for a charge-off and 0 for a fully paid loan, so its mean gives the rate.

### 4. What is the difference between charge-off rate and charge-off contribution?

Rate uses the segment's own loan count as its denominator. Contribution divides a segment's charge-offs by all charge-offs, so a large segment can contribute many events even if its within-segment rate is not highest.

### 5. Explain precision, capture, and lift for the review queue.

Precision is charge-offs found divided by loans reviewed. Capture is charge-offs found divided by all charge-offs in the sample. Lift is queue precision divided by the overall sample charge-off rate; it describes concentration relative to reviewing a random loan on average.

### 6. What does a 10% review capacity mean here?

It means ranking the sample and examining the top 10% of its loans, which is 5,000 loans for a 50,000-row sample. It is an analytical capacity scenario, not an actual review operation.

### 7. Why is total original principal not the same as credit loss?

Original principal is the amount initially borrowed. Loss calculation would require exposure at default, recoveries, timing, and possibly discounting; those data are absent. I therefore label this metric as principal, not loss or savings.

### 8. Why include counts beside segment rates?

Rates from small segments can move substantially when only a few outcomes change. Counts reveal the denominator and help reviewers avoid over-interpreting volatile percentages.

## Data preparation and validation

### 9. Why exclude loans without a resolved outcome?

An unresolved status cannot safely be classified as either a charge-off or fully paid loan. The preparation step retains only the two stated resolved outcomes so the target denominator is meaningful.

### 10. How did you handle duplicates?

The sample preparation removes exact duplicates across the selected 15 fields. This is a conservative row-level check; without a loan ID, it cannot establish that two records refer to the same loan or borrower.

### 11. What happens to missing values?

Preparation requires grade and utilization because they are the ranking inputs and excludes rows missing either. Other missing values are not automatically imputed; the analysis reports their presence and only uses fields needed for each metric.

### 12. Why can a DTI ratio exceed 100%?

DTI compares reported debt obligations to income under a particular source definition. A value above 100% may be possible and should be investigated, but silently capping or deleting it would alter the sample without evidence.

### 13. How do you parse the term and issue date?

The term string is checked against a number-plus-months pattern and converted into an integer. The month text is parsed using `%b-%Y`, yielding a sortable date and issue year; invalid formats raise an error instead of being silently coerced.

### 14. How do you know the sample is reproducible?

The source revision, selected columns, filter rules, sample size, and random seed are recorded in the preparation script. Re-running it against the pinned source should recreate the same sample, subject to the source file remaining available and unchanged at that revision.

### 15. What checks would you perform before presenting results?

Check schema, row count, duplicate rows, missingness, allowed outcomes, grades, date parsing, and numeric types. Then reconcile totals: charge-offs plus fully paid loans must equal the sample size, and grouped counts must sum to the same totals.

### 16. Why not fill missing values with zero?

Zero has real business meaning for amounts and ratios and is not equivalent to unknown. Filling with zero could materially distort means, bands, and ranking. Missingness should be understood and handled according to the field's definition.

## Strategy analysis and interpretation

### 17. Why compare grade and utilization?

They are two interpretable risk signals already present in the selected dataset, allowing a simple equal-capacity historical benchmark. The comparison is not intended to prove either signal is sufficient or suitable for policy.

### 18. Why is charge-off status not used to rank loans?

It is the outcome being evaluated and would not be known at the time a real review decision is made. Using it to select loans would leak the answer into the ranking.

### 19. Why shuffle before sorting?

Many loans share grade and may share utilization. A fixed-seed shuffle gives reproducible row order among equal values, avoiding accidental dependence on the source file's ordering.

### 20. What does the tie-order sensitivity test tell you?

It shows how the observed counts change under several deterministic row orders within the same sample. Its range is not a confidence interval, because the loans and outcomes are not independently resampled.

### 21. What is the risk-weight sensitivity analysis?

It blends normalized grade risk rank and utilization percentile rank at illustrative weights from all utilization to all grade, then measures capture at several capacities. It shows how conclusions respond to a chosen rule; the weights are not trained or optimized.

### 22. Does the higher historical capture mean the strategy prevents more defaults?

No. Capture only counts historical charge-off labels among the loans that would have been prioritized. The analysis does not observe an intervention, counterfactual outcomes, prevented losses, or review decisions.

### 23. What is the random-review reference line?

It is the expected capture percentage under random selection in expectation: reviewing 10% of a population would capture about 10% of its charge-offs on average. A particular random queue can vary around that reference.

### 24. How would you test whether the signal generalizes?

Use an out-of-time validation set from later issue vintages, with outcome maturity and definitions checked. Keep ranking rules fixed before testing, report uncertainty and segment counts, and account for borrower overlap if identifiers become available.

### 25. What important selection bias remains?

The dataset includes issued loans with resolved outcomes, not rejected applications or unresolved loans. It cannot describe applicants who were never booked and may not represent a current portfolio or policy environment.

## SQL, reporting, and communication

### 26. What SQL concepts does the project demonstrate?

It uses conditional aggregation, `GROUP BY`, common table expressions, `CASE`-based bands, window functions, and `ROW_NUMBER()` for equal-capacity rankings. The queries are SQLite-compatible and operate on the source fields.

### 27. How do you avoid denominator mistakes in SQL?

I name the count and rate columns explicitly, use `100.0` to avoid integer division, and calculate within-group rates using the group denominator. For charge-off contribution, I divide by the portfolio-wide count of charge-offs instead.

### 28. Which Power BI measures would you show?

Loan count, original principal, charged-off count, fully paid count, and observed charge-off rate are core measures. Segment visuals should show counts with rates, use clear percentage formats, and avoid labeling principal as loss.

### 29. How would you communicate the main finding to a credit-risk manager?

State the portfolio baseline, the review capacity, charge-offs found, precision, and fully paid loans flagged. Then qualify that this is a retrospective association on resolved loans and propose an out-of-time test before any operational recommendation.

### 30. What would you improve with more data and time?

Obtain stable loan and borrower IDs, event dates, exposure and recovery cash flows, review costs, and later vintages. Then perform out-of-time validation, uncertainty analysis, fairness assessment, and an intervention or cost-benefit study appropriate to the decision.
