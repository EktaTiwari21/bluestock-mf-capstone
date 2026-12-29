"""Day 5: Export a clean Power BI–ready CSV data pack from SQLite + Day 4 outputs.

Creates ``dashboard/powerbi/data/`` containing all 11 star-schema tables plus
``fact_scorecard.csv`` (Day 4 composite scorecard), so Power BI Desktop can
import the full model natively via *Get Data -> Text/CSV* without requiring an
SQLite ODBC driver.
"""

from pathlib import Path
import sqlite3
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent
DB_PATH = PROJECT_ROOT / "data" / "db" / "bluestock_mf.db"
SCORECARD_PATH = PROJECT_ROOT / "data" / "processed" / "performance" / "fund_scorecard.csv"
OUT_DIR = PROJECT_ROOT / "dashboard" / "powerbi" / "data"

TABLES = [
    "dim_fund",
    "dim_date",
    "fact_nav",
    "fact_transactions",
    "fact_performance",
    "fact_portfolio",
    "fact_aum",
    "fact_sip_industry",
    "fact_category_inflows",
    "fact_folio_count",
    "fact_benchmarks",
]


def export_pack() -> None:
    """Export all star-schema tables and Day 4 scorecard to dashboard/powerbi/data/."""
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    print("BLUESTOCK - EXPORTING POWER BI DATA PACK")
    print("=" * 65)

    with sqlite3.connect(DB_PATH) as conn:
        for table in TABLES:
            df = pd.read_sql(f"SELECT * FROM {table}", conn)
            out_path = OUT_DIR / f"{table}.csv"
            df.to_csv(out_path, index=False, encoding="utf-8")
            print(f"  Exported {table + '.csv':<28} : {len(df):>7,} rows")

    # Also export Day 4 composite scorecard for Page 2 visuals
    if SCORECARD_PATH.exists():
        sc = pd.read_csv(SCORECARD_PATH, dtype={"amfi_code": str})
        sc_out = OUT_DIR / "fact_scorecard.csv"
        sc.to_csv(sc_out, index=False, encoding="utf-8")
        print(f"  Exported {'fact_scorecard.csv':<28} : {len(sc):>7,} rows")
    else:
        print("  [WARN] fund_scorecard.csv not found. Run compute_metrics.py first.")

    print("=" * 65)
    print(f"Power BI data pack ready at: {OUT_DIR}")


if __name__ == "__main__":
    export_pack()
