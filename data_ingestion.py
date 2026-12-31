"""Day 1: Ingest and inspect all 10 raw mutual fund CSV datasets.

Loads each CSV from ``data/raw/``, prints shape/dtypes/head/missing/duplicate
checks, and writes a preliminary summary to
``reports/day1_data_quality_summary.txt``.
"""

from pathlib import Path
import pandas as pd

# Find the project directory
PROJECT_ROOT = Path(__file__).resolve().parent
RAW_DATA_DIR = PROJECT_ROOT / "data" / "raw"
REPORT_DIR = PROJECT_ROOT / "reports"

# The 10 CSV files supplied by Bluestock
CSV_FILES = [
    "01_fund_master.csv",
    "02_nav_history.csv",
    "03_aum_by_fund_house.csv",
    "04_monthly_sip_inflows.csv",
    "05_category_inflows.csv",
    "06_industry_folio_count.csv",
    "07_scheme_performance.csv",
    "08_investor_transactions.csv",
    "09_portfolio_holdings.csv",
    "10_benchmark_indices.csv"
]

def load_dataset(file_path):
    """Read a CSV file using Pandas."""
    try:
        return pd.read_csv(file_path, low_memory=False)
    except UnicodeDecodeError:
        return pd.read_csv(
            file_path,
            encoding="latin-1",
            low_memory=False
        )

def inspect_dataset(file_name):
    """Load and inspect one dataset."""

    file_path = RAW_DATA_DIR / file_name

    if not file_path.exists():
        print(f"\nFILE NOT FOUND: {file_name}")
        return None, None

    df = load_dataset(file_path)

    print("\n" + "=" * 75)
    print(f"DATASET: {file_name}")
    print("=" * 75)

    # 1. Number of rows and columns
    print("\nSHAPE:")
    print(df.shape)

    # 2. Column data types
    print("\nDATA TYPES:")
    print(df.dtypes.to_string())

    # 3. First five records
    print("\nFIRST FIVE ROWS:")
    print(df.head().to_string(index=False))

    # 4. Initial data quality checks
    missing = df.isnull().sum()
    missing = missing[missing > 0]

    duplicate_count = df.duplicated().sum()

    print("\nPOSSIBLE DATA ISSUES:")

    if missing.empty:
        print("No missing values detected.")
    else:
        print("Missing values:")
        print(missing.to_string())

    print(f"Duplicate rows: {duplicate_count}")

    return df, {
        "file": file_name,
        "rows": df.shape[0],
        "columns": df.shape[1],
        "missing_values": int(df.isnull().sum().sum()),
        "duplicate_rows": int(duplicate_count)
    }

def main():

    print("BLUESTOCK MUTUAL FUND DATA INGESTION")
    print("=" * 75)

    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    datasets = {}
    summaries = []

    for file_name in CSV_FILES:

        df, summary = inspect_dataset(file_name)

        if df is not None:
            datasets[file_name] = df
            summaries.append(summary)

    # Final summary
    print("\n" + "=" * 75)
    print("DATA INGESTION SUMMARY")
    print("=" * 75)

    for item in summaries:
        print(
            f"{item['file']}: "
            f"{item['rows']} rows, "
            f"{item['columns']} columns, "
            f"{item['missing_values']} missing values, "
            f"{item['duplicate_rows']} duplicate rows"
        )

    # Save a preliminary data quality report
    report_path = REPORT_DIR / "day1_data_quality_summary.txt"

    with open(report_path, "w", encoding="utf-8") as report:
        report.write("BLUESTOCK - DAY 1 DATA QUALITY SUMMARY\n\n")

        for item in summaries:
            report.write(
                f"{item['file']}\n"
                f"Rows: {item['rows']}\n"
                f"Columns: {item['columns']}\n"
                f"Missing values: {item['missing_values']}\n"
                f"Duplicate rows: {item['duplicate_rows']}\n\n"
            )

    print(f"\nReport saved to: {report_path}")

    print(f"\nSuccessfully loaded {len(datasets)} out of "
          f"{len(CSV_FILES)} expected datasets.")

if __name__ == "__main__":
    main()