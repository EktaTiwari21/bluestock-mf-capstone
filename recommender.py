"""Day 6: Risk-appetite-based mutual fund recommendation engine.

Matches an investor's risk appetite (``Low``, ``Moderate``, or ``High``) to
mutual fund schemes in ``data/db/bluestock_mf.db`` (enriched with Day 4
NAV-computed Sharpe ratios and composite scorecard metrics when available),
returning the top N funds ranked by Sharpe ratio.

Usage:
    python recommender.py --risk High --top 3
"""

from __future__ import annotations

import argparse
from pathlib import Path
import sqlite3
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent
DEFAULT_DB = PROJECT_ROOT / "data" / "db" / "bluestock_mf.db"
DEFAULT_SCORECARD = PROJECT_ROOT / "data" / "processed" / "performance" / "fund_scorecard.csv"

RISK_MAPPING: dict[str, list[str]] = {
    "low": ["Low"],
    "moderate": ["Moderate", "Moderately High"],
    "high": ["High", "Very High"],
}


def load_fund_universe(
    db_path: Path = DEFAULT_DB,
    scorecard_path: Path = DEFAULT_SCORECARD,
    use_nav_computed: bool = True,
) -> pd.DataFrame:
    """Load mutual fund universe with risk grades and Sharpe ratios."""
    with sqlite3.connect(db_path) as conn:
        df = pd.read_sql(
            """
            SELECT
                f.amfi_code,
                f.scheme_name,
                f.fund_house,
                f.category,
                f.sub_category,
                f.plan,
                f.risk_category,
                f.expense_ratio_pct,
                p.aum_crore,
                p.return_3yr_pct AS provided_3yr_pct,
                p.sharpe_ratio   AS provided_sharpe_ratio
            FROM dim_fund AS f
            JOIN fact_performance AS p ON f.amfi_code = p.amfi_code
            """,
            conn,
        )

    if use_nav_computed and scorecard_path.exists():
        sc = pd.read_csv(scorecard_path, dtype={"amfi_code": str})
        df = df.merge(
            sc[
                [
                    "amfi_code",
                    "cagr_3yr_pct",
                    "sharpe_ratio",
                    "max_drawdown_pct",
                    "composite_score",
                ]
            ],
            on="amfi_code",
            how="left",
        )
        df["return_3yr_pct"] = df["cagr_3yr_pct"].fillna(df["provided_3yr_pct"])
        df["sharpe_ratio"] = df["sharpe_ratio"].fillna(df["provided_sharpe_ratio"])
    else:
        df["return_3yr_pct"] = df["provided_3yr_pct"]
        df["sharpe_ratio"] = df["provided_sharpe_ratio"]
        df["max_drawdown_pct"] = float("nan")
        df["composite_score"] = float("nan")

    return df


def recommend_funds(
    risk_appetite: str,
    top_n: int = 3,
    plan: str | None = None,
    db_path: Path = DEFAULT_DB,
    scorecard_path: Path = DEFAULT_SCORECARD,
    use_nav_computed: bool = True,
) -> pd.DataFrame:
    """Return top N funds by Sharpe ratio matching the investor's risk appetite.

    Args:
        risk_appetite: ``'Low'``, ``'Moderate'``, or ``'High'`` (case-insensitive).
        top_n: Number of recommended schemes to return (default 3).
        plan: Optional filter (``'Direct'`` or ``'Regular'``).
        db_path: Path to SQLite database.
        scorecard_path: Path to Day 4 ``fund_scorecard.csv``.
        use_nav_computed: Use Day 4 NAV-computed Sharpe when True, else snapshot.

    Returns:
        DataFrame of recommended schemes sorted by descending Sharpe ratio.
    """
    key = risk_appetite.strip().lower()
    if key not in RISK_MAPPING:
        valid = ", ".join(k.title() for k in RISK_MAPPING)
        raise ValueError(f"Invalid risk_appetite '{risk_appetite}'. Choose from: {valid}.")

    universe = load_fund_universe(db_path, scorecard_path, use_nav_computed)
    allowed_grades = RISK_MAPPING[key]
    filtered = universe[universe["risk_category"].isin(allowed_grades)].copy()

    if plan is not None:
        filtered = filtered[filtered["plan"].str.lower() == plan.strip().lower()]

    if filtered.empty:
        return filtered

    recs = (
        filtered.sort_values(["sharpe_ratio", "composite_score"], ascending=[False, False])
        .head(top_n)
        .reset_index(drop=True)
    )
    recs.insert(0, "rank", recs.index + 1)
    return recs[
        [
            "rank",
            "amfi_code",
            "scheme_name",
            "fund_house",
            "sub_category",
            "plan",
            "risk_category",
            "return_3yr_pct",
            "sharpe_ratio",
            "expense_ratio_pct",
            "max_drawdown_pct",
            "composite_score",
        ]
    ]


def print_recommendations(risk_appetite: str, top_n: int = 3, plan: str | None = None) -> pd.DataFrame:
    """Pretty-print recommendations for a given risk appetite."""
    recs = recommend_funds(risk_appetite, top_n=top_n, plan=plan)
    grades = ", ".join(RISK_MAPPING[risk_appetite.strip().lower()])
    print("=" * 95)
    print(f"FUND RECOMMENDATIONS | Risk Appetite: {risk_appetite.title()} (SEBI grades: {grades})")
    print("=" * 95)
    print(recs.to_string(index=False))
    print()
    return recs


def main() -> None:
    parser = argparse.ArgumentParser(description="Bluestock Mutual Fund Recommender")
    parser.add_argument("--risk", choices=["Low", "Moderate", "High", "low", "moderate", "high"],
                        help="Investor risk appetite profile. Omit to display all three profiles.")
    parser.add_argument("--top", type=int, default=3, help="Number of schemes to return (default: 3).")
    parser.add_argument("--plan", choices=["Direct", "Regular"], default=None, help="Optional plan filter.")
    args = parser.parse_args()

    profiles = [args.risk] if args.risk else ["Low", "Moderate", "High"]
    for profile in profiles:
        print_recommendations(profile, top_n=args.top, plan=args.plan)


if __name__ == "__main__":
    main()
