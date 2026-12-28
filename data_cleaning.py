"""Day 2: Data cleaning, validation, and standardization pipeline.

Reads all 10 raw CSV datasets from ``data/raw/``, applies defensive cleaning,
type normalization, deduplication, range checks, foreign-key validation, and
derived-field creation, then writes cleaned CSVs to ``data/processed/`` and a
summary report to ``reports/day2_cleaning_report.txt``.

Raw files in ``data/raw/`` are never modified.
"""

from pathlib import Path
import re
import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent
RAW_DIR = PROJECT_ROOT / "data" / "raw"
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
REPORT_DIR = PROJECT_ROOT / "reports"
REPORT_PATH = REPORT_DIR / "day2_cleaning_report.txt"


def _strip_text_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Trim leading/trailing whitespace and collapse internal double spaces."""
    result = df.copy()
    for col in result.select_dtypes(include=["object", "string"]).columns:
        result[col] = (
            result[col]
            .astype("string")
            .str.strip()
            .str.replace(r"\s+", " ", regex=True)
        )
    return result


def _normalize_amfi_code(series: pd.Series) -> pd.Series:
    """Store AMFI scheme codes consistently as trimmed numeric strings."""
    return (
        series.astype(str)
        .str.strip()
        .str.replace(r"\.0$", "", regex=True)
    )


def _format_iso_date(series: pd.Series, col_name: str, dataset: str) -> pd.Series:
    """Parse dates to datetime and format as ISO YYYY-MM-DD strings."""
    parsed = pd.to_datetime(series, errors="coerce")
    bad = int(parsed.isna().sum())
    if bad:
        raise ValueError(f"{dataset}: {bad} unparseable dates in '{col_name}'")
    return parsed


def clean_fund_master(log: list[str]) -> pd.DataFrame:
    """Clean 01_fund_master.csv (dim_fund)."""
    df = pd.read_csv(RAW_DIR / "01_fund_master.csv")
    raw_rows = len(df)
    df = _strip_text_columns(df)
    df["amfi_code"] = _normalize_amfi_code(df["amfi_code"])
    df["launch_date"] = _format_iso_date(
        df["launch_date"], "launch_date", "01_fund_master.csv"
    ).dt.strftime("%Y-%m-%d")

    numeric_cols = [
        "expense_ratio_pct",
        "exit_load_pct",
        "min_sip_amount",
        "min_lumpsum_amount",
    ]
    for col in numeric_cols:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    df = df.drop_duplicates(subset=["amfi_code"]).sort_values("amfi_code")

    out_of_range = int(
        ((df["expense_ratio_pct"] < 0.1) | (df["expense_ratio_pct"] > 2.5)).sum()
    )
    missing = int(df.isna().sum().sum())
    df.to_csv(PROCESSED_DIR / "clean_01_fund_master.csv", index=False)

    log.append(
        f"01_fund_master.csv -> clean_01_fund_master.csv | "
        f"rows: {raw_rows} -> {len(df)} | nulls: {missing} | "
        f"expense_ratio outside [0.1, 2.5]: {out_of_range} | "
        f"range: {df['expense_ratio_pct'].min():.2f}% - {df['expense_ratio_pct'].max():.2f}%"
    )
    return df


def clean_nav_history(valid_codes: set[str], log: list[str]) -> pd.DataFrame:
    """Clean 02_nav_history.csv (fact_nav) with holiday forward-fill safeguard."""
    df = pd.read_csv(RAW_DIR / "02_nav_history.csv")
    raw_rows = len(df)

    df["amfi_code"] = _normalize_amfi_code(df["amfi_code"])
    df["date"] = _format_iso_date(df["date"], "date", "02_nav_history.csv")
    df["nav"] = pd.to_numeric(df["nav"], errors="coerce")

    # Deduplicate (amfi_code, date) and drop invalid non-positive NAV rows
    df = df.sort_values(["amfi_code", "date"]).drop_duplicates(
        subset=["amfi_code", "date"], keep="last"
    )
    invalid_nav = int((df["nav"].isna() | (df["nav"] <= 0)).sum())
    if invalid_nav:
        df.loc[df["nav"] <= 0, "nav"] = np.nan

    # Reindex each scheme onto the full business-day calendar and forward-fill
    all_bdays = pd.bdate_range(df["date"].min(), df["date"].max())
    filled_parts: list[pd.DataFrame] = []
    total_ffilled = 0
    for code, group in df.groupby("amfi_code", sort=True):
        g = group.set_index("date")[["nav"]].reindex(all_bdays)
        before_na = int(g["nav"].isna().sum())
        g["nav"] = g["nav"].ffill().bfill()
        total_ffilled += before_na
        g["amfi_code"] = code
        g["daily_return_pct"] = (g["nav"].pct_change() * 100.0).round(6)
        g = g.reset_index().rename(columns={"index": "date"})
        filled_parts.append(g[["amfi_code", "date", "nav", "daily_return_pct"]])

    cleaned = pd.concat(filled_parts, ignore_index=True)
    cleaned["nav"] = cleaned["nav"].round(4)

    # Validate FK against fund master
    unknown_codes = sorted(set(cleaned["amfi_code"]) - valid_codes)
    if unknown_codes:
        raise ValueError(f"Unknown AMFI codes in NAV history: {unknown_codes}")

    # Assert NAV > 0 after cleaning
    assert (cleaned["nav"] > 0).all(), "Found non-positive NAV after cleaning!"

    cleaned["date"] = cleaned["date"].dt.strftime("%Y-%m-%d")
    cleaned.to_csv(PROCESSED_DIR / "clean_02_nav_history.csv", index=False)

    log.append(
        f"02_nav_history.csv -> clean_02_nav_history.csv | "
        f"rows: {raw_rows} -> {len(cleaned)} | invalid_nav_fixed: {invalid_nav} | "
        f"bday_ffilled: {total_ffilled} | unknown_fk: {len(unknown_codes)} | "
        f"date_range: {cleaned['date'].min()} to {cleaned['date'].max()} | "
        f"daily_return_pct nulls (first day per fund): {int(cleaned['daily_return_pct'].isna().sum())}"
    )
    return cleaned


def clean_aum_by_fund_house(log: list[str]) -> pd.DataFrame:
    """Clean 03_aum_by_fund_house.csv (fact_aum)."""
    df = pd.read_csv(RAW_DIR / "03_aum_by_fund_house.csv")
    raw_rows = len(df)
    df = _strip_text_columns(df)
    df["date"] = _format_iso_date(
        df["date"], "date", "03_aum_by_fund_house.csv"
    ).dt.strftime("%Y-%m-%d")

    for col in ["aum_lakh_crore", "aum_crore", "num_schemes"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    df = df.drop_duplicates(subset=["date", "fund_house"]).sort_values(
        ["date", "aum_crore"], ascending=[True, False]
    )

    # Cross-check unit consistency: 1 lakh crore = 100,000 crore
    diff = (df["aum_crore"] - df["aum_lakh_crore"] * 100_000).abs()
    unit_mismatches = int((diff > 1.0).sum())

    df["aum_lakh_crore"] = df["aum_lakh_crore"].round(4)
    df["aum_crore"] = df["aum_crore"].round(2)
    df["num_schemes"] = df["num_schemes"].astype(int)
    df.to_csv(PROCESSED_DIR / "clean_03_aum_by_fund_house.csv", index=False)

    log.append(
        f"03_aum_by_fund_house.csv -> clean_03_aum_by_fund_house.csv | "
        f"rows: {raw_rows} -> {len(df)} | unit_mismatches: {unit_mismatches} | "
        f"nulls: {int(df.isna().sum().sum())} | "
        f"date_range: {df['date'].min()} to {df['date'].max()}"
    )
    return df


def clean_monthly_sip_inflows(log: list[str]) -> pd.DataFrame:
    """Clean 04_monthly_sip_inflows.csv (fact_sip_industry)."""
    df = pd.read_csv(RAW_DIR / "04_monthly_sip_inflows.csv")
    raw_rows = len(df)
    df = _strip_text_columns(df)

    # Validate YYYY-MM format
    bad_month = int((~df["month"].str.match(r"^\d{4}-\d{2}$")).sum())
    if bad_month:
        raise ValueError(f"04_monthly_sip_inflows.csv: {bad_month} invalid month values")

    num_cols = [
        "sip_inflow_crore",
        "active_sip_accounts_crore",
        "new_sip_accounts_lakh",
        "sip_aum_lakh_crore",
        "yoy_growth_pct",
    ]
    for col in num_cols:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    df = df.drop_duplicates(subset=["month"]).sort_values("month")
    assert (df["sip_inflow_crore"] > 0).all(), "Non-positive SIP inflow found!"

    # Keep first 12 months' yoy_growth_pct as NULL (no prior-year baseline)
    yoy_nulls = int(df["yoy_growth_pct"].isna().sum())
    df.to_csv(PROCESSED_DIR / "clean_04_monthly_sip_inflows.csv", index=False)

    log.append(
        f"04_monthly_sip_inflows.csv -> clean_04_monthly_sip_inflows.csv | "
        f"rows: {raw_rows} -> {len(df)} | yoy_growth_pct nulls (expected baseline): {yoy_nulls} | "
        f"month_range: {df['month'].min()} to {df['month'].max()}"
    )
    return df


def clean_category_inflows(log: list[str]) -> pd.DataFrame:
    """Clean 05_category_inflows.csv (fact_category_inflows)."""
    df = pd.read_csv(RAW_DIR / "05_category_inflows.csv")
    raw_rows = len(df)
    df = _strip_text_columns(df)
    bad_month = int((~df["month"].str.match(r"^\d{4}-\d{2}$")).sum())
    if bad_month:
        raise ValueError(f"05_category_inflows.csv: {bad_month} invalid month values")

    df["net_inflow_crore"] = pd.to_numeric(df["net_inflow_crore"], errors="coerce")
    df = df.drop_duplicates(subset=["month", "category"]).sort_values(
        ["month", "category"]
    )
    df.to_csv(PROCESSED_DIR / "clean_05_category_inflows.csv", index=False)

    log.append(
        f"05_category_inflows.csv -> clean_05_category_inflows.csv | "
        f"rows: {raw_rows} -> {len(df)} | nulls: {int(df.isna().sum().sum())} | "
        f"categories: {df['category'].nunique()} | "
        f"month_range: {df['month'].min()} to {df['month'].max()}"
    )
    return df


def clean_industry_folio_count(log: list[str]) -> pd.DataFrame:
    """Clean 06_industry_folio_count.csv (fact_folio_count)."""
    df = pd.read_csv(RAW_DIR / "06_industry_folio_count.csv")
    raw_rows = len(df)
    df = _strip_text_columns(df)
    bad_month = int((~df["month"].str.match(r"^\d{4}-\d{2}$")).sum())
    if bad_month:
        raise ValueError(f"06_industry_folio_count.csv: {bad_month} invalid month values")

    num_cols = [
        "total_folios_crore",
        "equity_folios_crore",
        "debt_folios_crore",
        "hybrid_folios_crore",
        "others_folios_crore",
    ]
    for col in num_cols:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    df = df.drop_duplicates(subset=["month"]).sort_values("month")
    parts_sum = (
        df["equity_folios_crore"]
        + df["debt_folios_crore"]
        + df["hybrid_folios_crore"]
        + df["others_folios_crore"]
    )
    max_rounding_diff = float((df["total_folios_crore"] - parts_sum).abs().max())
    df.to_csv(PROCESSED_DIR / "clean_06_industry_folio_count.csv", index=False)

    log.append(
        f"06_industry_folio_count.csv -> clean_06_industry_folio_count.csv | "
        f"rows: {raw_rows} -> {len(df)} | nulls: {int(df.isna().sum().sum())} | "
        f"max_parts_sum_diff: {max_rounding_diff:.4f} crore | "
        f"month_range: {df['month'].min()} to {df['month'].max()}"
    )
    return df


def clean_scheme_performance(valid_codes: set[str], log: list[str]) -> pd.DataFrame:
    """Clean 07_scheme_performance.csv (fact_performance)."""
    df = pd.read_csv(RAW_DIR / "07_scheme_performance.csv")
    raw_rows = len(df)
    df = _strip_text_columns(df)
    df["amfi_code"] = _normalize_amfi_code(df["amfi_code"])

    numeric_cols = [
        "return_1yr_pct",
        "return_3yr_pct",
        "return_5yr_pct",
        "benchmark_3yr_pct",
        "alpha",
        "beta",
        "sharpe_ratio",
        "sortino_ratio",
        "std_dev_ann_pct",
        "max_drawdown_pct",
        "aum_crore",
        "expense_ratio_pct",
        "morningstar_rating",
    ]
    for col in numeric_cols:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    df = df.drop_duplicates(subset=["amfi_code"]).sort_values("amfi_code")

    unknown_codes = sorted(set(df["amfi_code"]) - valid_codes)
    if unknown_codes:
        raise ValueError(f"Unknown AMFI codes in scheme performance: {unknown_codes}")

    # Flag Sharpe anomalies (negative or unusually high > 3.0, e.g. low-vol debt)
    def _sharpe_flag(val: float) -> str:
        if pd.isna(val):
            return "MISSING"
        if val < 0:
            return "NEGATIVE"
        if val > 3.0:
            return "HIGH_OUTLIER"
        return "NORMAL"

    df["sharpe_flag"] = df["sharpe_ratio"].apply(_sharpe_flag)
    df["expense_ratio_valid"] = (
        (df["expense_ratio_pct"] >= 0.1) & (df["expense_ratio_pct"] <= 2.5)
    ).astype(int)
    df["morningstar_rating"] = df["morningstar_rating"].astype(int)

    neg_sharpe = int((df["sharpe_flag"] == "NEGATIVE").sum())
    high_sharpe = df.loc[
        df["sharpe_flag"] == "HIGH_OUTLIER", ["amfi_code", "scheme_name", "category", "sharpe_ratio"]
    ]
    invalid_exp = int((df["expense_ratio_valid"] == 0).sum())

    df.to_csv(PROCESSED_DIR / "clean_07_scheme_performance.csv", index=False)

    log.append(
        f"07_scheme_performance.csv -> clean_07_scheme_performance.csv | "
        f"rows: {raw_rows} -> {len(df)} | nulls: {int(df.isna().sum().sum())} | "
        f"negative_sharpe: {neg_sharpe} | high_sharpe(>3.0): {len(high_sharpe)} | "
        f"expense_ratio_invalid: {invalid_exp}"
    )
    if not high_sharpe.empty:
        log.append("  High Sharpe outlier schemes (>3.0, inspect in Day 3/4):")
        for _, row in high_sharpe.iterrows():
            log.append(
                f"    - {row['amfi_code']} | {row['scheme_name']} ({row['category']}): "
                f"sharpe={row['sharpe_ratio']}"
            )
    return df


def _standardize_tx_type(value: str) -> str:
    """Standardize transaction_type to SIP / Lumpsum / Redemption."""
    if not isinstance(value, str):
        return ""
    norm = re.sub(r"[^a-z]", "", value.lower())
    if "sip" in norm:
        return "SIP"
    if "lump" in norm:
        return "Lumpsum"
    if "redemp" in norm or "redeem" in norm:
        return "Redemption"
    return value.strip().title()


def clean_investor_transactions(valid_codes: set[str], log: list[str]) -> pd.DataFrame:
    """Clean 08_investor_transactions.csv (fact_transactions)."""
    df = pd.read_csv(RAW_DIR / "08_investor_transactions.csv")
    raw_rows = len(df)
    df = _strip_text_columns(df)
    df["amfi_code"] = _normalize_amfi_code(df["amfi_code"])
    df["transaction_date"] = _format_iso_date(
        df["transaction_date"], "transaction_date", "08_investor_transactions.csv"
    ).dt.strftime("%Y-%m-%d")

    df["transaction_type"] = df["transaction_type"].apply(_standardize_tx_type)
    df["city_tier"] = df["city_tier"].str.upper()
    df["kyc_status"] = df["kyc_status"].str.title()
    df["amount_inr"] = pd.to_numeric(df["amount_inr"], errors="coerce")
    df["annual_income_lakh"] = pd.to_numeric(df["annual_income_lakh"], errors="coerce")

    df = df.drop_duplicates()
    non_positive = int((df["amount_inr"].isna() | (df["amount_inr"] <= 0)).sum())
    if non_positive:
        df = df[df["amount_inr"] > 0].copy()

    unknown_codes = sorted(set(df["amfi_code"]) - valid_codes)
    if unknown_codes:
        raise ValueError(f"Unknown AMFI codes in investor transactions: {unknown_codes}")

    # Validate allowed categorical domains
    assert set(df["transaction_type"].unique()) <= {"SIP", "Lumpsum", "Redemption"}
    assert set(df["kyc_status"].unique()) <= {"Verified", "Pending"}
    assert set(df["city_tier"].unique()) <= {"T30", "B30"}

    df = df.sort_values(["transaction_date", "investor_id", "amfi_code"]).reset_index(
        drop=True
    )
    df.insert(0, "tx_id", range(1, len(df) + 1))
    df["amount_inr"] = df["amount_inr"].round(0).astype(int)
    df.to_csv(PROCESSED_DIR / "clean_08_investor_transactions.csv", index=False)

    log.append(
        f"08_investor_transactions.csv -> clean_08_investor_transactions.csv | "
        f"rows: {raw_rows} -> {len(df)} | non_positive_removed: {non_positive} | "
        f"unknown_fk: {len(unknown_codes)} | unique_investors: {df['investor_id'].nunique()} | "
        f"date_range: {df['transaction_date'].min()} to {df['transaction_date'].max()}"
    )
    return df


def clean_portfolio_holdings(
    valid_codes: set[str], fund_master: pd.DataFrame, log: list[str]
) -> pd.DataFrame:
    """Clean 09_portfolio_holdings.csv (fact_portfolio)."""
    df = pd.read_csv(RAW_DIR / "09_portfolio_holdings.csv")
    raw_rows = len(df)
    df = _strip_text_columns(df)
    df["amfi_code"] = _normalize_amfi_code(df["amfi_code"])
    df["stock_symbol"] = df["stock_symbol"].str.upper()
    df["portfolio_date"] = _format_iso_date(
        df["portfolio_date"], "portfolio_date", "09_portfolio_holdings.csv"
    ).dt.strftime("%Y-%m-%d")

    for col in ["weight_pct", "market_value_cr", "current_price_inr"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    df = df.drop_duplicates(subset=["amfi_code", "stock_symbol", "portfolio_date"])
    df = df.sort_values(["amfi_code", "weight_pct"], ascending=[True, False])

    unknown_codes = sorted(set(df["amfi_code"]) - valid_codes)
    if unknown_codes:
        raise ValueError(f"Unknown AMFI codes in portfolio holdings: {unknown_codes}")

    missing_from_holdings = sorted(valid_codes - set(df["amfi_code"]))
    missing_cats = (
        fund_master[fund_master["amfi_code"].isin(missing_from_holdings)][
            ["amfi_code", "scheme_name", "category", "sub_category"]
        ]
        .to_dict(orient="records")
    )

    df.to_csv(PROCESSED_DIR / "clean_09_portfolio_holdings.csv", index=False)

    log.append(
        f"09_portfolio_holdings.csv -> clean_09_portfolio_holdings.csv | "
        f"rows: {raw_rows} -> {len(df)} | nulls: {int(df.isna().sum().sum())} | "
        f"unique_schemes: {df['amfi_code'].nunique()} (schemes without equity holdings: {len(missing_from_holdings)})"
    )
    if missing_cats:
        sub_counts = pd.DataFrame(missing_cats)["category"].value_counts().to_dict()
        log.append(f"  Schemes excluded from equity holdings (by category): {sub_counts}")
    return df


def clean_benchmark_indices(log: list[str]) -> pd.DataFrame:
    """Clean 10_benchmark_indices.csv (fact_benchmarks)."""
    df = pd.read_csv(RAW_DIR / "10_benchmark_indices.csv")
    raw_rows = len(df)
    df = _strip_text_columns(df)
    df["index_name"] = df["index_name"].str.upper()
    df["date"] = _format_iso_date(df["date"], "date", "10_benchmark_indices.csv")
    df["close_value"] = pd.to_numeric(df["close_value"], errors="coerce")

    df = df.sort_values(["index_name", "date"]).drop_duplicates(
        subset=["index_name", "date"], keep="last"
    )
    assert (df["close_value"] > 0).all(), "Non-positive benchmark close value found!"

    df["daily_return_pct"] = (
        df.groupby("index_name")["close_value"].pct_change() * 100.0
    ).round(6)
    df["date"] = df["date"].dt.strftime("%Y-%m-%d")
    df = df.reset_index(drop=True)
    df.to_csv(PROCESSED_DIR / "clean_10_benchmark_indices.csv", index=False)

    log.append(
        f"10_benchmark_indices.csv -> clean_10_benchmark_indices.csv | "
        f"rows: {raw_rows} -> {len(df)} | indices: {df['index_name'].nunique()} | "
        f"date_range: {df['date'].min()} to {df['date'].max()} | "
        f"daily_return_pct nulls (first day per index): {int(df['daily_return_pct'].isna().sum())}"
    )
    return df


def main() -> None:
    """Execute cleaning for all 10 datasets and write the summary report."""
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    log: list[str] = [
        "BLUESTOCK - DAY 2 DATA CLEANING & VALIDATION REPORT",
        "=" * 75,
        "",
    ]

    fund_master = clean_fund_master(log)
    valid_codes = set(fund_master["amfi_code"])

    clean_nav_history(valid_codes, log)
    clean_aum_by_fund_house(log)
    clean_monthly_sip_inflows(log)
    clean_category_inflows(log)
    clean_industry_folio_count(log)
    clean_scheme_performance(valid_codes, log)
    clean_investor_transactions(valid_codes, log)
    clean_portfolio_holdings(valid_codes, fund_master, log)
    clean_benchmark_indices(log)

    log.extend(["", "=" * 75, "ALL 10 DATASETS CLEANED AND VALIDATED SUCCESSFULLY."])

    report_text = "\n".join(log) + "\n"
    REPORT_PATH.write_text(report_text, encoding="utf-8")
    print(report_text)
    print(f"Report saved to: {REPORT_PATH}")


if __name__ == "__main__":
    main()
