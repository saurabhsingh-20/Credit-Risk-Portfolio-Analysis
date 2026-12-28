"""Reproducible descriptive analysis for the LendingClub loan sample."""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd


REQUIRED_COLUMNS = (
    "loan_amnt",
    "term",
    "int_rate",
    "installment",
    "grade",
    "sub_grade",
    "annual_inc",
    "issue_d",
    "loan_status",
    "purpose",
    "dti",
    "revol_bal",
    "revol_util",
    "open_acc",
    "total_acc",
)
RESOLVED_STATUSES = {"Fully Paid", "Charged Off"}
GRADE_RISK = {grade: score for score, grade in enumerate("ABCDEFG")}
COLORS = {
    "navy": "#17365D",
    "blue": "#2F75B5",
    "teal": "#168C82",
    "gold": "#D6A23A",
    "red": "#B54747",
    "gray": "#667085",
}


def prepare_sample(
    source_path: str | Path,
    output_path: str | Path,
    sample_size: int = 50_000,
    seed: int = 42,
) -> pd.DataFrame:
    """Recreate the sample using only resolved outcomes and the supplied seed."""
    if sample_size <= 0:
        raise ValueError("sample_size must be positive.")
    data = pd.read_csv(source_path, usecols=REQUIRED_COLUMNS)
    eligible = data.loc[
        data["loan_status"].isin(RESOLVED_STATUSES)
        & data["grade"].notna()
        & data["revol_util"].notna()
    ].drop_duplicates()
    if len(eligible) < sample_size:
        raise ValueError(
            f"Only {len(eligible):,} eligible rows are available; "
            f"cannot sample {sample_size:,} without replacement."
        )
    sample = eligible.sample(n=sample_size, replace=False, random_state=seed)
    destination = Path(output_path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    sample.to_csv(destination, index=False)
    return sample


def load_and_validate(path: str | Path) -> pd.DataFrame:
    """Load the selected loan sample and validate its analytical assumptions."""
    data = pd.read_csv(path)
    missing_columns = sorted(set(REQUIRED_COLUMNS) - set(data.columns))
    if missing_columns:
        raise ValueError(f"Dataset is missing required columns: {missing_columns}")
    if data.empty:
        raise ValueError("Dataset is empty.")
    if data.duplicated().any():
        raise ValueError("Dataset contains exact duplicate rows.")
    if data["loan_status"].isna().any():
        raise ValueError("Dataset contains loans without a resolved outcome.")
    statuses = set(data["loan_status"].dropna().unique())
    if statuses != RESOLVED_STATUSES:
        raise ValueError(
            "Expected only resolved outcomes "
            f"{sorted(RESOLVED_STATUSES)}; found {sorted(statuses)}."
        )
    invalid_grades = sorted(set(data["grade"].dropna()) - set("ABCDEFG"))
    if invalid_grades or data["grade"].isna().any():
        raise ValueError(f"Grade values are missing or invalid: {invalid_grades}")
    for column in ("loan_amnt", "int_rate", "annual_inc", "dti", "revol_util"):
        data[column] = pd.to_numeric(data[column], errors="raise")
    if data["revol_util"].isna().any():
        raise ValueError("Dataset contains missing revolving utilization values.")
    return data


def enrich_data(data: pd.DataFrame) -> pd.DataFrame:
    """Add derived fields without changing the source columns."""
    enriched = data.copy()
    terms = enriched["term"].astype("string").str.extract(r"^\s*(\d+)\s+months?\s*$", expand=False)
    if terms.isna().any():
        raise ValueError("Term values must use a '<number> months' format.")
    enriched["term_months"] = terms.astype(int)
    enriched["issue_month"] = pd.to_datetime(
        enriched["issue_d"], format="%b-%Y", errors="raise"
    )
    enriched["issue_year"] = enriched["issue_month"].dt.year
    enriched["charged_off"] = enriched["loan_status"].eq("Charged Off").astype("int8")
    enriched["dti_band"] = pd.cut(
        enriched["dti"],
        [-float("inf"), 10, 20, 30, float("inf")],
        labels=["Below 10", "10 to <20", "20 to <30", "30+"],
        right=False,
    )
    enriched["utilization_band"] = pd.cut(
        enriched["revol_util"],
        [-float("inf"), 30, 50, 75, 90, float("inf")],
        labels=["Below 30%", "30 to <50%", "50 to <75%", "75 to <90%", "90%+"],
        right=False,
    )
    return enriched


def grouped_outcomes(data: pd.DataFrame, field: str) -> pd.DataFrame:
    """Return loan count, charge-off count, and within-group rate."""
    result = (
        data.groupby(field, observed=True)["charged_off"]
        .agg(loans="size", charge_offs="sum", charge_off_rate="mean")
        .reset_index()
    )
    result["charge_off_rate_pct"] = result.pop("charge_off_rate") * 100
    return result


def evaluate_queue(
    queue: pd.DataFrame, total_charge_offs: int, capacity_pct: int
) -> dict[str, float | int]:
    """Evaluate the top-ranked loans at a review capacity expressed as percent."""
    if not 0 < capacity_pct <= 100:
        raise ValueError("capacity_pct must be between 1 and 100.")
    if total_charge_offs <= 0:
        raise ValueError("total_charge_offs must be positive to calculate capture and lift.")
    review_count = len(queue) * capacity_pct // 100
    if review_count == 0:
        raise ValueError("Review capacity selects zero loans.")
    found = int(queue.head(review_count)["charged_off"].sum())
    precision = found / review_count
    portfolio_rate = total_charge_offs / len(queue)
    return {
        "reviews": review_count,
        "charge_offs_found": found,
        "fully_paid_reviewed": review_count - found,
        "precision_pct": 100 * precision,
        "capture_pct": 100 * found / total_charge_offs,
        "lift": precision / portfolio_rate,
    }


def evaluate_strategies(
    data: pd.DataFrame,
    capacities: tuple[int, ...] = (5, 10, 20),
    tie_seed: int = 42,
) -> pd.DataFrame:
    """Compare weak-grade and high-utilization rankings at equal capacities."""
    total_charge_offs = int(data["charged_off"].sum())
    shuffled = data.sample(frac=1, random_state=tie_seed)
    queues = {
        "Weak grade": shuffled.sort_values("grade", ascending=False, kind="stable"),
        "High utilization": shuffled.sort_values(
            "revol_util", ascending=False, kind="stable"
        ),
    }
    rows = []
    for capacity in capacities:
        for rule, queue in queues.items():
            rows.append(
                {
                    "capacity_pct": capacity,
                    "rule": rule,
                    **evaluate_queue(queue, total_charge_offs, capacity),
                }
            )
    return pd.DataFrame(rows)


def evaluate_weight_sensitivity(
    data: pd.DataFrame,
    weights: tuple[float, ...] = (0, 0.25, 0.5, 0.75, 1),
    capacities: tuple[int, ...] = (5, 10, 20),
    tie_seed: int = 42,
) -> pd.DataFrame:
    """Compare illustrative weighted grade/utilization ranks, not optimized weights."""
    if any(not 0 <= weight <= 1 for weight in weights):
        raise ValueError("Weights must be between 0 and 1.")
    total_charge_offs = int(data["charged_off"].sum())
    base = data.sample(frac=1, random_state=tie_seed).copy()
    base["_grade_risk"] = base["grade"].map(GRADE_RISK)
    if base["_grade_risk"].isna().any():
        raise ValueError("Only grades A through G can be ranked.")
    base["_grade_risk"] = base["_grade_risk"] / 6
    base["_utilization_rank"] = base["revol_util"].rank(method="average", pct=True)

    rows = []
    for weight in weights:
        ranked = base.assign(
            _combined_score=weight * base["_grade_risk"]
            + (1 - weight) * base["_utilization_rank"]
        ).sort_values("_combined_score", ascending=False, kind="stable")
        for capacity in capacities:
            rows.append(
                {
                    "grade_weight_pct": round(weight * 100),
                    "utilization_weight_pct": round((1 - weight) * 100),
                    "capacity_pct": capacity,
                    **evaluate_queue(ranked, total_charge_offs, capacity),
                }
            )
    return pd.DataFrame(rows)


def evaluate_tie_sensitivity(
    data: pd.DataFrame, capacity_pct: int = 10, seeds: range = range(10)
) -> pd.DataFrame:
    """Measure observed variation caused by row ordering within tied ranks."""
    total_charge_offs = int(data["charged_off"].sum())
    rows = []
    for seed in seeds:
        shuffled = data.sample(frac=1, random_state=seed)
        weak_grade = shuffled.sort_values("grade", ascending=False, kind="stable")
        high_utilization = shuffled.sort_values(
            "revol_util", ascending=False, kind="stable"
        )
        grade_found = evaluate_queue(weak_grade, total_charge_offs, capacity_pct)[
            "charge_offs_found"
        ]
        utilization_found = evaluate_queue(
            high_utilization, total_charge_offs, capacity_pct
        )["charge_offs_found"]
        rows.append(
            {
                "seed": seed,
                "weak_grade_found": grade_found,
                "high_utilization_found": utilization_found,
                "difference": grade_found - utilization_found,
            }
        )
    return pd.DataFrame(rows)


def make_charts(
    grade_summary: pd.DataFrame,
    dti_summary: pd.DataFrame,
    utilization_summary: pd.DataFrame,
    strategies: pd.DataFrame,
    weight_sensitivity: pd.DataFrame,
    loans: pd.DataFrame,
    output_dir: str | Path,
) -> list[Path]:
    """Save portfolio charts using a restrained banking palette."""
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update(
        {
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.titleweight": "bold",
            "axes.labelcolor": COLORS["navy"],
            "xtick.color": COLORS["gray"],
            "ytick.color": COLORS["gray"],
            "text.color": COLORS["navy"],
            "font.size": 10,
        }
    )
    files = []

    status_counts = loans["loan_status"].value_counts().reindex(
        ["Fully Paid", "Charged Off"], fill_value=0
    )
    fig, ax = plt.subplots(figsize=(7, 4.5), layout="constrained")
    bars = ax.bar(
        status_counts.index,
        status_counts.values,
        color=[COLORS["blue"], COLORS["red"]],
    )
    ax.bar_label(bars, labels=[f"{value:,}" for value in status_counts.values], padding=3)
    ax.set(title="Resolved loan outcome distribution", xlabel="Loan outcome", ylabel="Loans")
    files.append(_save_figure(fig, output / "loan_status_distribution.png"))

    fig, ax = plt.subplots(figsize=(8, 4.5), layout="constrained")
    ax.hist(loans["loan_amnt"], bins=30, color=COLORS["blue"], edgecolor="white")
    ax.set(title="Original loan amount distribution", xlabel="Original principal (USD)", ylabel="Loans")
    files.append(_save_figure(fig, output / "loan_amount_distribution.png"))

    fig, ax = plt.subplots(figsize=(8, 4.5), layout="constrained")
    bars = ax.bar(
        grade_summary["grade"],
        grade_summary["charge_off_rate_pct"],
        color=[COLORS["blue"] if grade != "G" else COLORS["red"] for grade in grade_summary["grade"]],
    )
    ax.bar_label(bars, fmt="%.1f%%", padding=3)
    ax.set(title="Observed charge-off rate by LendingClub grade", xlabel="Loan grade", ylabel="Charge-off rate (%)")
    ax.set_ylim(0, grade_summary["charge_off_rate_pct"].max() * 1.18)
    files.append(_save_figure(fig, output / "chargeoff_by_grade.png"))

    fig, ax = plt.subplots(figsize=(8, 4.5), layout="constrained")
    ax.bar(dti_summary["dti_band"].astype(str), dti_summary["charge_off_rate_pct"], color=COLORS["teal"])
    ax.set(title="Observed charge-off rate by DTI band", xlabel="Debt-to-income ratio band (%)", ylabel="Charge-off rate (%)")
    files.append(_save_figure(fig, output / "chargeoff_by_dti.png"))

    fig, ax = plt.subplots(figsize=(8, 4.5), layout="constrained")
    ax.bar(
        utilization_summary["utilization_band"].astype(str),
        utilization_summary["charge_off_rate_pct"],
        color=COLORS["gold"],
    )
    ax.set(title="Observed charge-off rate by revolving utilization", xlabel="Revolving utilization band", ylabel="Charge-off rate (%)")
    ax.tick_params(axis="x", rotation=12)
    files.append(_save_figure(fig, output / "chargeoff_by_utilization.png"))

    fig, ax = plt.subplots(figsize=(8, 4.5), layout="constrained")
    yearly_rate = loans.groupby("issue_year", observed=True)["charged_off"].mean().mul(100)
    ax.plot(
        yearly_rate.index,
        yearly_rate.values,
        marker="o",
        linewidth=2.3,
        color=COLORS["navy"],
    )
    ax.set(title="Observed charge-off rate by issue year", xlabel="Issue year", ylabel="Charge-off rate (%)")
    ax.set_xticks(sorted(loans["issue_year"].dropna().unique()))
    files.append(_save_figure(fig, output / "chargeoff_by_issue_year.png"))

    fig, ax = plt.subplots(figsize=(8, 4.8), layout="constrained")
    for rule, part in strategies.groupby("rule", sort=False):
        color = COLORS["blue"] if rule == "Weak grade" else COLORS["teal"]
        ax.plot(part["capacity_pct"], part["capture_pct"], marker="o", linewidth=2.3, label=rule, color=color)
    capacity_line = strategies["capacity_pct"].drop_duplicates().sort_values()
    ax.plot(capacity_line, capacity_line, "--", color=COLORS["gray"], label="Random-review reference")
    ax.set(title="Charge-offs captured at equal review capacities", xlabel="Loans reviewed (% of sample)", ylabel="All sample charge-offs captured (%)")
    ax.legend(frameon=False)
    files.append(_save_figure(fig, output / "strategy_capacity_comparison.png"))

    pivot = weight_sensitivity.pivot(
        index="grade_weight_pct", columns="capacity_pct", values="capture_pct"
    )
    fig, ax = plt.subplots(figsize=(8, 4.8), layout="constrained")
    image = ax.imshow(pivot, cmap="YlGnBu", aspect="auto")
    ax.set_xticks(range(len(pivot.columns)), [f"{value}%" for value in pivot.columns])
    ax.set_yticks(range(len(pivot.index)), [f"{value}% grade" for value in pivot.index])
    ax.set(title="Capture sensitivity to risk-rule weights", xlabel="Review capacity", ylabel="Illustrative grade weight")
    for row in range(pivot.shape[0]):
        for col in range(pivot.shape[1]):
            ax.text(col, row, f"{pivot.iloc[row, col]:.1f}%", ha="center", va="center", color=COLORS["navy"])
    fig.colorbar(image, ax=ax, label="Charge-off capture (%)")
    files.append(_save_figure(fig, output / "weight_sensitivity.png"))
    return files


def _save_figure(fig: plt.Figure, path: Path) -> Path:
    fig.savefig(path, dpi=180, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return path
