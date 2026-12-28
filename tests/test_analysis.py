from pathlib import Path
import sys

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.credit_risk_analysis import (  # noqa: E402
    enrich_data,
    evaluate_queue,
    evaluate_weight_sensitivity,
    load_and_validate,
    prepare_sample,
)


def loan_rows():
    return pd.DataFrame(
        {
            "loan_amnt": [1000, 2000, 3000, 4000],
            "term": ["36 months"] * 4,
            "int_rate": [8.0, 10.0, 12.0, 14.0],
            "installment": [30, 60, 90, 120],
            "grade": ["A", "B", "F", "G"],
            "sub_grade": ["A1", "B1", "F1", "G1"],
            "annual_inc": [40000, 50000, 60000, 70000],
            "issue_d": ["Jan-2012", "Feb-2012", "Mar-2012", "Apr-2012"],
            "loan_status": ["Fully Paid", "Fully Paid", "Charged Off", "Charged Off"],
            "purpose": ["car", "debt_consolidation", "car", "home_improvement"],
            "dti": [5, 15, 25, 35],
            "revol_bal": [100, 200, 300, 400],
            "revol_util": [10, 95, 20, 70],
            "open_acc": [2, 3, 4, 5],
            "total_acc": [5, 6, 7, 8],
        }
    )


def test_preparation_filters_to_resolved_rows_and_is_reproducible(tmp_path):
    source = pd.concat(
        [
            loan_rows(),
            loan_rows().iloc[[0]].assign(loan_status="Current"),
            loan_rows().iloc[[0]],
        ],
        ignore_index=True,
    )
    source_path = tmp_path / "source.csv"
    source.to_csv(source_path, index=False)
    first_path, second_path = tmp_path / "first.csv", tmp_path / "second.csv"

    first = prepare_sample(source_path, first_path, sample_size=3, seed=7)
    second = prepare_sample(source_path, second_path, sample_size=3, seed=7)

    pd.testing.assert_frame_equal(first, second)
    assert len(first) == 3
    assert set(first["loan_status"]) <= {"Fully Paid", "Charged Off"}
    assert not first.duplicated().any()


def test_validation_rejects_unresolved_statuses(tmp_path):
    path = tmp_path / "unresolved.csv"
    loan_rows().assign(loan_status=["Current"] * 4).to_csv(path, index=False)

    with pytest.raises(ValueError, match="resolved outcomes"):
        load_and_validate(path)


def test_validation_rejects_missing_outcomes(tmp_path):
    path = tmp_path / "missing_outcome.csv"
    loan_rows().assign(loan_status=["Fully Paid", "Charged Off", "Fully Paid", None]).to_csv(
        path, index=False
    )

    with pytest.raises(ValueError, match="without a resolved outcome"):
        load_and_validate(path)


def test_enrichment_and_queue_metrics_are_consistent():
    enriched = enrich_data(loan_rows())
    metrics = evaluate_queue(enriched.sort_values("grade", ascending=False), 2, 50)

    assert enriched["issue_year"].tolist() == [2012] * 4
    assert enriched["charged_off"].sum() == 2
    assert metrics["reviews"] == 2
    assert metrics["charge_offs_found"] == 2
    assert metrics["fully_paid_reviewed"] == 0
    assert metrics["precision_pct"] == 100
    assert metrics["capture_pct"] == 100


def test_weight_sensitivity_endpoints_match_single_signal_rankings():
    enriched = enrich_data(loan_rows())
    result = evaluate_weight_sensitivity(
        enriched, weights=(0, 1), capacities=(50,), tie_seed=42
    )

    at_zero = result.loc[result["grade_weight_pct"].eq(0)].iloc[0]
    at_hundred = result.loc[result["grade_weight_pct"].eq(100)].iloc[0]
    assert at_zero["charge_offs_found"] == 1
    assert at_hundred["charge_offs_found"] == 2


def test_queue_rejects_zero_capacity():
    data = enrich_data(loan_rows())
    with pytest.raises(ValueError, match="zero loans"):
        evaluate_queue(data, 2, 1)


def test_queue_rejects_undefined_capture_baseline():
    data = enrich_data(loan_rows())
    with pytest.raises(ValueError, match="total_charge_offs must be positive"):
        evaluate_queue(data, 0, 10)
