"""Day 4: Compute fund performance, risk metrics, and composite scorecard.

Reads ``fact_nav``, ``fact_benchmarks``, ``dim_fund``, and ``fact_performance``
from ``data/db/bluestock_mf.db`` and writes all 7 analytical CSV outputs to
``data/processed/performance/``:
  1. returns_computed.csv
  2. cagr_report.csv
  3. sharpe_values.csv
  4. sortino_values.csv
  5. alpha_beta.csv
  6. max_drawdown.csv
  7. fund_scorecard.csv
"""

from pathlib import Path
import sqlite3
import numpy as np
import pandas as pd
from scipy import stats

PROJECT_ROOT = Path(__file__).resolve().parent
DB_PATH = PROJECT_ROOT / "data" / "db" / "bluestock_mf.db"
OUT_DIR = PROJECT_ROOT / "data" / "processed" / "performance"

TRADING_DAYS = 252
RISK_FREE_RATE_ANN = 0.065  # 6.5% RBI repo-rate proxy per capstone specification
RF_DAILY = RISK_FREE_RATE_ANN / TRADING_DAYS


def load_source_data() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Load required tables from the SQLite star-schema database."""
    with sqlite3.connect(DB_PATH) as conn:
        dim_fund = pd.read_sql("SELECT * FROM dim_fund", conn)
        fact_nav = pd.read_sql(
            "SELECT amfi_code, date, nav FROM fact_nav ORDER BY amfi_code, date",
            conn,
        )
        fact_bench = pd.read_sql(
            "SELECT date, index_name, close_value FROM fact_benchmarks ORDER BY index_name, date",
            conn,
        )
        fact_perf = pd.read_sql(
            "SELECT amfi_code, aum_crore, return_1yr_pct, return_3yr_pct, return_5yr_pct, "
            "sharpe_ratio, sortino_ratio, alpha, beta, max_drawdown_pct, morningstar_rating "
            "FROM fact_performance",
            conn,
        )
    fact_nav["date"] = pd.to_datetime(fact_nav["date"])
    fact_bench["date"] = pd.to_datetime(fact_bench["date"])
    return dim_fund, fact_nav, fact_bench, fact_perf


def compute_all_metrics() -> dict[str, pd.DataFrame]:
    """Compute all Day 4 performance & risk metrics and export CSV reports."""
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    dim_fund, fact_nav, fact_bench, fact_perf = load_source_data()

    meta_cols = [
        "amfi_code",
        "scheme_name",
        "fund_house",
        "category",
        "sub_category",
        "plan",
        "expense_ratio_pct",
        "risk_category",
        "benchmark",
    ]
    meta = dim_fund[meta_cols].copy()

    # Pivot NAV & daily returns (rows = dates, cols = amfi_code)
    nav_piv = fact_nav.pivot(index="date", columns="amfi_code", values="nav").sort_index()
    ret_piv = nav_piv.pct_change().dropna(how="all")

    # Benchmark daily returns aligned to exact NAV return dates
    bench_piv = fact_bench.pivot(index="date", columns="index_name", values="close_value").sort_index()
    bench_ret_piv = bench_piv.pct_change().dropna(how="all")
    r_nifty100 = bench_ret_piv["NIFTY100"].reindex(ret_piv.index).dropna()
    r_nifty50 = bench_ret_piv["NIFTY50"].reindex(ret_piv.index).dropna()

    # 1. Daily returns & annualised return per scheme
    returns_rows = []
    cagr_rows = []
    sharpe_rows = []
    sortino_rows = []
    ab_rows = []
    dd_rows = []

    for code in sorted(nav_piv.columns):
        nav_s = nav_piv[code].dropna()
        ret_s = nav_s.pct_change().dropna()
        n_obs = len(ret_s)

        # Compounded daily product annualised return: (1 + r).prod()^(252/n) - 1
        total_growth = float((1.0 + ret_s).prod())
        ann_return_pct = (total_growth ** (TRADING_DAYS / n_obs) - 1.0) * 100.0
        ann_vol_pct = float(ret_s.std(ddof=1) * np.sqrt(TRADING_DAYS) * 100.0)
        mean_daily = float(ret_s.mean())
        std_daily = float(ret_s.std(ddof=1))

        returns_rows.append(
            {
                "amfi_code": code,
                "start_date": nav_s.index.min().strftime("%Y-%m-%d"),
                "end_date": nav_s.index.max().strftime("%Y-%m-%d"),
                "trading_days": int(len(nav_s)),
                "return_observations": int(n_obs),
                "total_return_pct": round((total_growth - 1.0) * 100.0, 2),
                "annualised_return_pct": round(ann_return_pct, 2),
                "annualised_volatility_pct": round(ann_vol_pct, 2),
                "mean_daily_return_pct": round(mean_daily * 100.0, 5),
                "std_daily_return_pct": round(std_daily * 100.0, 5),
            }
        )

        # 2. CAGR (1Y = 252 trading days, 3Y = 756 trading days, Full Period)
        def _cagr(days_back: int) -> float:
            if len(nav_s) <= days_back:
                return np.nan
            start_val = float(nav_s.iloc[-(days_back + 1)])
            end_val = float(nav_s.iloc[-1])
            years = days_back / TRADING_DAYS
            return ((end_val / start_val) ** (1.0 / years) - 1.0) * 100.0

        cagr_1y = _cagr(TRADING_DAYS)
        cagr_3y = _cagr(TRADING_DAYS * 3)
        cagr_full = ann_return_pct
        prov_5y = float(
            fact_perf.loc[fact_perf["amfi_code"] == code, "return_5yr_pct"].iloc[0]
        )

        cagr_rows.append(
            {
                "amfi_code": code,
                "nav_start": round(float(nav_s.iloc[0]), 4),
                "nav_end": round(float(nav_s.iloc[-1]), 4),
                "years_available": round(n_obs / TRADING_DAYS, 2),
                "cagr_1yr_pct": round(cagr_1y, 2),
                "cagr_3yr_pct": round(cagr_3y, 2),
                "cagr_full_period_pct": round(cagr_full, 2),
                "cagr_5yr_nav_pct": np.nan,  # Only ~4.56 yrs of daily NAV history
                "cagr_5yr_provided_pct": round(prov_5y, 2),
            }
        )

        # 3. Sharpe Ratio (annualised, Rf = 6.5%)
        sharpe_ann = (
            ((mean_daily - RF_DAILY) / std_daily) * np.sqrt(TRADING_DAYS)
            if std_daily > 0
            else np.nan
        )
        sharpe_rows.append(
            {
                "amfi_code": code,
                "risk_free_rate_pct": RISK_FREE_RATE_ANN * 100.0,
                "annualised_return_pct": round(ann_return_pct, 2),
                "annualised_volatility_pct": round(ann_vol_pct, 2),
                "excess_return_pct": round(ann_return_pct - RISK_FREE_RATE_ANN * 100.0, 2),
                "sharpe_ratio": round(float(sharpe_ann), 3),
            }
        )

        # 4. Sortino Ratio (PDF: downside std on negative return days; also LPM2)
        neg_days = ret_s[ret_s < 0]
        downside_std_neg = float(neg_days.std(ddof=1)) if len(neg_days) >= 2 else np.nan
        sortino_pdf = (
            ((mean_daily - RF_DAILY) / downside_std_neg) * np.sqrt(TRADING_DAYS)
            if pd.notna(downside_std_neg) and downside_std_neg > 0
            else np.nan
        )
        lpm2 = float(np.sqrt(np.mean(np.minimum(ret_s.values, 0.0) ** 2)))
        sortino_lpm2 = (
            ((mean_daily - RF_DAILY) / lpm2) * np.sqrt(TRADING_DAYS)
            if lpm2 > 0
            else np.nan
        )
        sortino_rows.append(
            {
                "amfi_code": code,
                "negative_return_days": int(len(neg_days)),
                "downside_std_ann_pct": round(downside_std_neg * np.sqrt(TRADING_DAYS) * 100.0, 2)
                if pd.notna(downside_std_neg)
                else np.nan,
                "sortino_ratio": round(float(sortino_pdf), 3) if pd.notna(sortino_pdf) else np.nan,
                "sortino_ratio_lpm2": round(float(sortino_lpm2), 3)
                if pd.notna(sortino_lpm2)
                else np.nan,
            }
        )

        # 5. Alpha, Beta, Tracking Error & Information Ratio vs NIFTY 100 (OLS)
        aligned = pd.concat([ret_s.rename("fund"), r_nifty100.rename("bench")], axis=1).dropna()
        reg = stats.linregress(aligned["bench"].values, aligned["fund"].values)
        beta = float(reg.slope)
        alpha_ann_pct = float(reg.intercept) * TRADING_DAYS * 100.0
        jensen_alpha_pct = (
            (aligned["fund"].mean() - RF_DAILY)
            - beta * (aligned["bench"].mean() - RF_DAILY)
        ) * TRADING_DAYS * 100.0

        active_ret = aligned["fund"] - aligned["bench"]
        te_ann_pct = float(active_ret.std(ddof=1) * np.sqrt(TRADING_DAYS) * 100.0)
        info_ratio = (
            float((active_ret.mean() * TRADING_DAYS) / (active_ret.std(ddof=1) * np.sqrt(TRADING_DAYS)))
            if active_ret.std(ddof=1) > 0
            else np.nan
        )

        # Also tracking error vs NIFTY 50
        aligned50 = pd.concat([ret_s.rename("fund"), r_nifty50.rename("b50")], axis=1).dropna()
        te_nifty50_pct = float(
            (aligned50["fund"] - aligned50["b50"]).std(ddof=1) * np.sqrt(TRADING_DAYS) * 100.0
        )

        ab_rows.append(
            {
                "amfi_code": code,
                "benchmark_used": "NIFTY100",
                "alpha_ann_pct": round(alpha_ann_pct, 2),
                "jensen_alpha_ann_pct": round(float(jensen_alpha_pct), 2),
                "beta": round(beta, 4),
                "r_squared": round(float(reg.rvalue ** 2), 4),
                "p_value_beta": round(float(reg.pvalue), 4),
                "tracking_error_nifty100_pct": round(te_ann_pct, 2),
                "tracking_error_nifty50_pct": round(te_nifty50_pct, 2),
                "information_ratio_nifty100": round(info_ratio, 3) if pd.notna(info_ratio) else np.nan,
            }
        )

        # 6. Maximum Drawdown
        running_max = nav_s.cummax()
        dd = nav_s / running_max - 1.0
        trough_dt = dd.idxmin()
        max_dd_pct = float(dd.min() * 100.0)
        peak_dt = nav_s.loc[:trough_dt].idxmax()
        peak_val = float(nav_s.loc[peak_dt])

        post_trough = nav_s.loc[trough_dt:]
        recovered = post_trough[post_trough >= peak_val]
        if len(recovered) > 0:
            recovery_dt = recovered.index[0].strftime("%Y-%m-%d")
            duration_days = int((recovered.index[0] - peak_dt).days)
        else:
            recovery_dt = "Not Recovered"
            duration_days = int((nav_s.index[-1] - peak_dt).days)

        dd_rows.append(
            {
                "amfi_code": code,
                "max_drawdown_pct": round(max_dd_pct, 2),
                "peak_date": peak_dt.strftime("%Y-%m-%d"),
                "peak_nav": round(peak_val, 4),
                "trough_date": trough_dt.strftime("%Y-%m-%d"),
                "trough_nav": round(float(nav_s.loc[trough_dt]), 4),
                "recovery_date": recovery_dt,
                "drawdown_duration_days": duration_days,
            }
        )

    returns_df = meta[["amfi_code", "scheme_name", "fund_house", "category", "sub_category", "plan"]].merge(
        pd.DataFrame(returns_rows), on="amfi_code"
    )
    cagr_df = meta[["amfi_code", "scheme_name", "fund_house", "category", "sub_category", "plan"]].merge(
        pd.DataFrame(cagr_rows), on="amfi_code"
    )
    sharpe_df = meta[["amfi_code", "scheme_name", "fund_house", "category", "sub_category", "plan"]].merge(
        pd.DataFrame(sharpe_rows), on="amfi_code"
    )
    sortino_df = meta[["amfi_code", "scheme_name", "fund_house", "category", "sub_category", "plan"]].merge(
        pd.DataFrame(sortino_rows), on="amfi_code"
    )
    ab_df = meta[["amfi_code", "scheme_name", "fund_house", "category", "sub_category", "plan"]].merge(
        pd.DataFrame(ab_rows), on="amfi_code"
    )
    dd_df = meta[["amfi_code", "scheme_name", "fund_house", "category", "sub_category", "plan"]].merge(
        pd.DataFrame(dd_rows), on="amfi_code"
    )

    # 7. Composite Fund Scorecard (0–100) using exact PDF weights:
    #    30% 3Y return rank + 25% Sharpe rank + 20% Alpha rank
    #    + 15% Expense ratio rank (inverse) + 10% Max DD rank (inverse)
    sc = (
        meta
        .merge(fact_perf[["amfi_code", "aum_crore", "morningstar_rating"]], on="amfi_code")
        .merge(cagr_df[["amfi_code", "cagr_1yr_pct", "cagr_3yr_pct", "cagr_full_period_pct"]], on="amfi_code")
        .merge(sharpe_df[["amfi_code", "annualised_volatility_pct", "sharpe_ratio"]], on="amfi_code")
        .merge(sortino_df[["amfi_code", "sortino_ratio"]], on="amfi_code")
        .merge(ab_df[["amfi_code", "alpha_ann_pct", "beta", "tracking_error_nifty100_pct", "information_ratio_nifty100"]], on="amfi_code")
        .merge(dd_df[["amfi_code", "max_drawdown_pct", "peak_date", "trough_date", "recovery_date"]], on="amfi_code")
    )

    sc["rank_3yr_return"] = sc["cagr_3yr_pct"].rank(ascending=True, pct=True) * 100.0
    sc["rank_sharpe"] = sc["sharpe_ratio"].rank(ascending=True, pct=True) * 100.0
    sc["rank_alpha"] = sc["alpha_ann_pct"].rank(ascending=True, pct=True) * 100.0
    sc["rank_expense_inv"] = sc["expense_ratio_pct"].rank(ascending=False, pct=True) * 100.0
    # max_drawdown_pct is negative, so higher (closer to 0) = shallower = better
    sc["rank_max_dd_inv"] = sc["max_drawdown_pct"].rank(ascending=True, pct=True) * 100.0

    sc["composite_score"] = (
        0.30 * sc["rank_3yr_return"]
        + 0.25 * sc["rank_sharpe"]
        + 0.20 * sc["rank_alpha"]
        + 0.15 * sc["rank_expense_inv"]
        + 0.10 * sc["rank_max_dd_inv"]
    ).round(2)

    for col in ["rank_3yr_return", "rank_sharpe", "rank_alpha", "rank_expense_inv", "rank_max_dd_inv"]:
        sc[col] = sc[col].round(1)

    sc = sc.sort_values("composite_score", ascending=False).reset_index(drop=True)
    sc["overall_rank"] = sc.index + 1
    sc["category_rank"] = sc.groupby("category")["composite_score"].rank(
        ascending=False, method="min"
    ).astype(int)

    outputs = {
        "returns_computed.csv": returns_df,
        "cagr_report.csv": cagr_df,
        "sharpe_values.csv": sharpe_df,
        "sortino_values.csv": sortino_df,
        "alpha_beta.csv": ab_df,
        "max_drawdown.csv": dd_df,
        "fund_scorecard.csv": sc,
    }

    print("BLUESTOCK - DAY 4 PERFORMANCE METRICS COMPUTATION")
    print("=" * 75)
    for fname, df in outputs.items():
        path = OUT_DIR / fname
        df.to_csv(path, index=False)
        print(f"  Saved {fname:<24} : {len(df):>3} rows x {df.shape[1]:>2} cols -> {path.relative_to(PROJECT_ROOT)}")

    print("\nTOP 5 FUNDS BY COMPOSITE SCORECARD (0-100):")
    print(
        sc[["overall_rank", "scheme_name", "category", "plan", "cagr_3yr_pct", "sharpe_ratio", "alpha_ann_pct", "max_drawdown_pct", "expense_ratio_pct", "composite_score"]]
        .head(5)
        .to_string(index=False)
    )
    return outputs


if __name__ == "__main__":
    compute_all_metrics()
