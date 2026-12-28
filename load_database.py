"""Day 2: Build and load the SQLite star-schema database using SQLAlchemy.

Creates ``data/db/bluestock_mf.db`` from ``sql/schema.sql`` (preserving all
PRIMARY KEY, FOREIGN KEY, CHECK constraints, and indexes), generates
``dim_date``, loads all 10 cleaned CSVs from ``data/processed/`` with
``if_exists="append"``, and verifies row counts and foreign-key integrity.
"""

from pathlib import Path
import pandas as pd
from sqlalchemy import create_engine, event, text

PROJECT_ROOT = Path(__file__).resolve().parent
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
DB_DIR = PROJECT_ROOT / "data" / "db"
DB_PATH = DB_DIR / "bluestock_mf.db"
SCHEMA_PATH = PROJECT_ROOT / "sql" / "schema.sql"


def build_dim_date(start_date: str = "2022-01-01", end_date: str = "2026-12-31") -> pd.DataFrame:
    """Create a complete calendar date dimension covering all fact tables."""
    dates = pd.date_range(start=start_date, end=end_date, freq="D")
    return pd.DataFrame(
        {
            "date_id": dates.strftime("%Y-%m-%d"),
            "year": dates.year,
            "quarter": dates.quarter,
            "month": dates.month,
            "month_name": dates.strftime("%B"),
            "year_month": dates.strftime("%Y-%m"),
            "day": dates.day,
            "day_of_week": dates.strftime("%A"),
            "is_weekday": (dates.day_of_week < 5).astype(int),
        }
    )


def _read_clean(filename: str, text_cols: tuple[str, ...] = ()) -> pd.DataFrame:
    """Load a cleaned CSV while preserving identifier columns as strings."""
    dtype_map = {col: str for col in text_cols}
    return pd.read_csv(PROCESSED_DIR / filename, dtype=dtype_map)


def load_all_tables() -> None:
    """Recreate schema and load all 11 star-schema tables into SQLite."""
    DB_DIR.mkdir(parents=True, exist_ok=True)
    if not SCHEMA_PATH.exists():
        raise FileNotFoundError(f"Schema file not found: {SCHEMA_PATH}")

    engine = create_engine(f"sqlite:///{DB_PATH.as_posix()}")

    # Enforce foreign-key constraints on every SQLite connection
    @event.listens_for(engine, "connect")
    def _enable_sqlite_fk(dbapi_conn, _connection_record):
        cursor = dbapi_conn.cursor()
        cursor.execute("PRAGMA foreign_keys = ON;")
        cursor.close()

    # 1. Execute DDL schema (preserves PK, FK, CHECK, and INDEX definitions)
    schema_sql = SCHEMA_PATH.read_text(encoding="utf-8")
    raw_conn = engine.raw_connection()
    try:
        raw_conn.executescript(schema_sql)
        raw_conn.commit()
    finally:
        raw_conn.close()

    # 2. Load dimensions first, then fact tables (FK-safe order)
    load_plan: list[tuple[str, pd.DataFrame]] = [
        ("dim_fund", _read_clean("clean_01_fund_master.csv", ("amfi_code",))),
        ("dim_date", build_dim_date()),
        ("fact_nav", _read_clean("clean_02_nav_history.csv", ("amfi_code",))),
        (
            "fact_transactions",
            _read_clean("clean_08_investor_transactions.csv", ("amfi_code", "investor_id")),
        ),
        (
            "fact_performance",
            _read_clean("clean_07_scheme_performance.csv", ("amfi_code",)),
        ),
        (
            "fact_portfolio",
            _read_clean("clean_09_portfolio_holdings.csv", ("amfi_code",)),
        ),
        ("fact_aum", _read_clean("clean_03_aum_by_fund_house.csv")),
        ("fact_sip_industry", _read_clean("clean_04_monthly_sip_inflows.csv")),
        ("fact_category_inflows", _read_clean("clean_05_category_inflows.csv")),
        ("fact_folio_count", _read_clean("clean_06_industry_folio_count.csv")),
        ("fact_benchmarks", _read_clean("clean_10_benchmark_indices.csv")),
    ]

    print("BLUESTOCK - LOADING SQLITE STAR SCHEMA DATABASE")
    print("=" * 70)
    print(f"Target DB: {DB_PATH}\n")

    with engine.begin() as conn:
        for table_name, df in load_plan:
            df.to_sql(table_name, conn, if_exists="append", index=False, chunksize=5000)
            loaded_count = conn.execute(
                text(f"SELECT COUNT(*) FROM {table_name}")
            ).scalar_one()
            assert loaded_count == len(df), (
                f"Row count mismatch for {table_name}: expected {len(df)}, got {loaded_count}"
            )
            print(f"  Loaded {table_name:<24} : {loaded_count:>7,} rows")

        # 3. Run SQLite foreign-key integrity check across all tables
        fk_errors = conn.execute(text("PRAGMA foreign_key_check")).fetchall()
        if fk_errors:
            raise RuntimeError(f"Foreign key violations detected: {fk_errors[:5]}")

    db_size_mb = DB_PATH.stat().st_size / (1024 * 1024)
    print("\n" + "=" * 70)
    print(f"Loaded {len(load_plan)} tables | Foreign key check: PASSED (0 violations)")
    print(f"Database file size: {db_size_mb:.2f} MB")


if __name__ == "__main__":
    load_all_tables()
