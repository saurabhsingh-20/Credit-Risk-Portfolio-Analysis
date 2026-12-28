-- SQLite business queries for data/raw/loans50k.csv.
-- Import the CSV into a table named loans. Calculated flags are derived here
-- so that the source sample remains unchanged.

-- 1. Portfolio baseline: counts and original principal, not realized loss.
SELECT
    COUNT(*) AS loan_count,
    SUM(CASE WHEN loan_status = 'Charged Off' THEN 1 ELSE 0 END) AS charge_offs,
    SUM(CASE WHEN loan_status = 'Fully Paid' THEN 1 ELSE 0 END) AS fully_paid,
    ROUND(100.0 * AVG(CASE WHEN loan_status = 'Charged Off' THEN 1.0 ELSE 0.0 END), 2)
        AS charge_off_rate_pct,
    ROUND(SUM(loan_amnt), 2) AS original_principal_usd
FROM loans;

-- 2. Grade-level volume, observed charge-off rate, and contribution to all charge-offs.
WITH grade_counts AS (
    SELECT
        grade,
        COUNT(*) AS loans,
        SUM(CASE WHEN loan_status = 'Charged Off' THEN 1 ELSE 0 END) AS charge_offs
    FROM loans
    GROUP BY grade
)
SELECT
    grade,
    loans,
    charge_offs,
    ROUND(100.0 * charge_offs / loans, 2) AS charge_off_rate_pct,
    ROUND(100.0 * charge_offs / SUM(charge_offs) OVER (), 2) AS charge_off_contribution_pct
FROM grade_counts
ORDER BY grade;

-- 3. Purpose-level volume and charge-off rate.
SELECT
    purpose,
    COUNT(*) AS loans,
    SUM(CASE WHEN loan_status = 'Charged Off' THEN 1 ELSE 0 END) AS charge_offs,
    ROUND(100.0 * AVG(CASE WHEN loan_status = 'Charged Off' THEN 1.0 ELSE 0.0 END), 2)
        AS charge_off_rate_pct
FROM loans
GROUP BY purpose
ORDER BY charge_off_rate_pct DESC, loans DESC;

-- 4. Term-level average interest rate and observed charge-off rate.
SELECT
    CAST(TRIM(REPLACE(term, 'months', '')) AS INTEGER) AS term_months,
    COUNT(*) AS loans,
    ROUND(AVG(int_rate), 2) AS average_interest_rate_pct,
    ROUND(100.0 * AVG(CASE WHEN loan_status = 'Charged Off' THEN 1.0 ELSE 0.0 END), 2)
        AS charge_off_rate_pct
FROM loans
GROUP BY term_months
ORDER BY term_months;

-- 5. Debt-to-income segments; bins use left-inclusive, right-exclusive boundaries.
WITH segmented AS (
    SELECT
        CASE
            WHEN dti < 10 THEN 'Below 10'
            WHEN dti < 20 THEN '10 to <20'
            WHEN dti < 30 THEN '20 to <30'
            ELSE '30+'
        END AS dti_band,
        loan_status
    FROM loans
)
SELECT
    dti_band,
    COUNT(*) AS loans,
    SUM(CASE WHEN loan_status = 'Charged Off' THEN 1 ELSE 0 END) AS charge_offs,
    ROUND(100.0 * AVG(CASE WHEN loan_status = 'Charged Off' THEN 1.0 ELSE 0.0 END), 2)
        AS charge_off_rate_pct
FROM segmented
GROUP BY dti_band
ORDER BY CASE dti_band
    WHEN 'Below 10' THEN 1 WHEN '10 to <20' THEN 2
    WHEN '20 to <30' THEN 3 ELSE 4 END;

-- 6. Revolving-utilization segments.
WITH segmented AS (
    SELECT
        CASE
            WHEN revol_util < 30 THEN 'Below 30%'
            WHEN revol_util < 50 THEN '30 to <50%'
            WHEN revol_util < 75 THEN '50 to <75%'
            WHEN revol_util < 90 THEN '75 to <90%'
            ELSE '90%+'
        END AS utilization_band,
        loan_status
    FROM loans
)
SELECT
    utilization_band,
    COUNT(*) AS loans,
    SUM(CASE WHEN loan_status = 'Charged Off' THEN 1 ELSE 0 END) AS charge_offs,
    ROUND(100.0 * AVG(CASE WHEN loan_status = 'Charged Off' THEN 1.0 ELSE 0.0 END), 2)
        AS charge_off_rate_pct
FROM segmented
GROUP BY utilization_band
ORDER BY CASE utilization_band
    WHEN 'Below 30%' THEN 1 WHEN '30 to <50%' THEN 2
    WHEN '50 to <75%' THEN 3 WHEN '75 to <90%' THEN 4 ELSE 5 END;

-- 7. Issue-year trend; descriptive only because vintages have different seasoning.
SELECT
    CAST(SUBSTR(issue_d, 5, 4) AS INTEGER) AS issue_year,
    COUNT(*) AS loans,
    SUM(CASE WHEN loan_status = 'Charged Off' THEN 1 ELSE 0 END) AS charge_offs,
    ROUND(100.0 * AVG(CASE WHEN loan_status = 'Charged Off' THEN 1.0 ELSE 0.0 END), 2)
        AS charge_off_rate_pct
FROM loans
GROUP BY issue_year
ORDER BY issue_year;

-- 8. Sub-grade segmentation, including segment volume.
SELECT
    sub_grade,
    COUNT(*) AS loans,
    SUM(CASE WHEN loan_status = 'Charged Off' THEN 1 ELSE 0 END) AS charge_offs,
    ROUND(100.0 * AVG(CASE WHEN loan_status = 'Charged Off' THEN 1.0 ELSE 0.0 END), 2)
        AS charge_off_rate_pct
FROM loans
GROUP BY sub_grade
ORDER BY sub_grade;

-- 9. Original loan-size buckets.
WITH segmented AS (
    SELECT
        CASE
            WHEN loan_amnt < 5000 THEN 'Below $5k'
            WHEN loan_amnt < 10000 THEN '$5k to <$10k'
            WHEN loan_amnt < 20000 THEN '$10k to <$20k'
            ELSE '$20k+'
        END AS loan_amount_band,
        loan_status
    FROM loans
)
SELECT
    loan_amount_band,
    COUNT(*) AS loans,
    SUM(CASE WHEN loan_status = 'Charged Off' THEN 1 ELSE 0 END) AS charge_offs,
    ROUND(100.0 * AVG(CASE WHEN loan_status = 'Charged Off' THEN 1.0 ELSE 0.0 END), 2)
        AS charge_off_rate_pct
FROM segmented
GROUP BY loan_amount_band
ORDER BY CASE loan_amount_band
    WHEN 'Below $5k' THEN 1 WHEN '$5k to <$10k' THEN 2
    WHEN '$10k to <$20k' THEN 3 ELSE 4 END;

-- 10. Annual-income buckets; income is not inflation-adjusted.
WITH segmented AS (
    SELECT
        CASE
            WHEN annual_inc < 30000 THEN 'Below $30k'
            WHEN annual_inc < 60000 THEN '$30k to <$60k'
            WHEN annual_inc < 100000 THEN '$60k to <$100k'
            ELSE '$100k+'
        END AS income_band,
        loan_status
    FROM loans
)
SELECT
    income_band,
    COUNT(*) AS loans,
    SUM(CASE WHEN loan_status = 'Charged Off' THEN 1 ELSE 0 END) AS charge_offs,
    ROUND(100.0 * AVG(CASE WHEN loan_status = 'Charged Off' THEN 1.0 ELSE 0.0 END), 2)
        AS charge_off_rate_pct
FROM segmented
GROUP BY income_band
ORDER BY CASE income_band
    WHEN 'Below $30k' THEN 1 WHEN '$30k to <$60k' THEN 2
    WHEN '$60k to <$100k' THEN 3 ELSE 4 END;

-- 11. Backtest a 10% review queue ordered by weakest grade, with deterministic tie order.
WITH ranked AS (
    SELECT
        loan_status,
        ROW_NUMBER() OVER (
            ORDER BY grade DESC, loan_amnt DESC, issue_d, sub_grade DESC, purpose,
                     int_rate, installment, annual_inc, term, dti, revol_bal,
                     revol_util, open_acc, total_acc, loan_status
        ) AS rank_num,
        COUNT(*) OVER () AS portfolio_size
    FROM loans
),
queue AS (
    SELECT *
    FROM ranked
    WHERE rank_num <= CAST(portfolio_size * 0.10 AS INTEGER)
)
SELECT
    COUNT(*) AS reviews,
    SUM(CASE WHEN loan_status = 'Charged Off' THEN 1 ELSE 0 END) AS charge_offs_found,
    SUM(CASE WHEN loan_status = 'Fully Paid' THEN 1 ELSE 0 END) AS fully_paid_reviewed,
    ROUND(100.0 * AVG(CASE WHEN loan_status = 'Charged Off' THEN 1.0 ELSE 0.0 END), 2)
        AS precision_pct
FROM queue;

-- 12. Compare grade and utilization review queues across review capacities.
WITH ranked AS (
    SELECT
        loan_status,
        ROW_NUMBER() OVER (
            ORDER BY grade DESC, loan_amnt DESC, issue_d, sub_grade DESC, purpose,
                     int_rate, installment, annual_inc, term, dti, revol_bal,
                     revol_util, open_acc, total_acc, loan_status
        )
            AS grade_rank,
        ROW_NUMBER() OVER (
            ORDER BY revol_util DESC, grade DESC, issue_d, loan_amnt DESC, sub_grade DESC,
                     purpose, int_rate, installment, annual_inc, term, dti, revol_bal,
                     open_acc, total_acc, loan_status
        )
            AS utilization_rank,
        COUNT(*) OVER () AS portfolio_size,
        SUM(CASE WHEN loan_status = 'Charged Off' THEN 1 ELSE 0 END) OVER ()
            AS total_charge_offs
    FROM loans
),
capacities(capacity_pct) AS (VALUES (5), (10), (20)),
strategies(rule) AS (VALUES ('Weak grade'), ('High utilization')),
selected AS (
    SELECT
        c.capacity_pct,
        s.rule,
        r.loan_status,
        r.total_charge_offs
    FROM capacities c
    CROSS JOIN strategies s
    CROSS JOIN ranked r
    WHERE
        (s.rule = 'Weak grade'
            AND r.grade_rank <= CAST(r.portfolio_size * c.capacity_pct / 100 AS INTEGER))
        OR
        (s.rule = 'High utilization'
            AND r.utilization_rank <= CAST(r.portfolio_size * c.capacity_pct / 100 AS INTEGER))
),
queue_counts AS (
    SELECT
        capacity_pct,
        rule,
        COUNT(*) AS reviews,
        SUM(CASE WHEN loan_status = 'Charged Off' THEN 1 ELSE 0 END) AS charge_offs_found,
        MAX(total_charge_offs) AS total_charge_offs
    FROM selected
    GROUP BY capacity_pct, rule
)
SELECT
    capacity_pct,
    rule,
    reviews,
    charge_offs_found,
    ROUND(100.0 * charge_offs_found / NULLIF(reviews, 0), 2) AS precision_pct,
    ROUND(100.0 * charge_offs_found / NULLIF(total_charge_offs, 0), 2) AS capture_pct
FROM queue_counts
ORDER BY capacity_pct, rule;
