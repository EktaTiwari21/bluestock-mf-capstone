"""Master end-to-end pipeline runner for the Bluestock MF Analytics Capstone.

Executes all reproducible pipeline stages in order:
  1. Day 1 — Raw data ingestion check (``data_ingestion.py``)
  2. Day 1 — AMFI code & metadata validation (``day1_validation.py``)
  3. Day 2 — Data cleaning & validation (``data_cleaning.py``)
  4. Day 2 — SQLite star-schema build & load (``load_database.py``)
  5. Day 2 — 10 analytical SQL queries (``run_queries.py``)
  6. Day 4 — Performance & risk metrics + scorecard (``compute_metrics.py``)
  7. Day 5 — Power BI CSV data pack export (``export_powerbi_pack.py``)
  8. Day 5 — Interactive HTML dashboard + PDF/PNG exports (``build_dashboard.py``)
  9. Day 6 — Risk-appetite fund recommendation preview (``recommender.py``)

Usage:
    python run_pipeline.py
    python run_pipeline.py --skip-day1
    python run_pipeline.py --with-docs
"""

from __future__ import annotations

import argparse
from pathlib import Path
import subprocess
import sys
import time

PROJECT_ROOT = Path(__file__).resolve().parent

CORE_STAGES: list[tuple[str, str]] = [
    ("Day 1: Raw CSV Ingestion Check", "data_ingestion.py"),
    ("Day 1: AMFI Code Validation", "day1_validation.py"),
    ("Day 2: Data Cleaning & Validation", "data_cleaning.py"),
    ("Day 2: Load SQLite Star Schema", "load_database.py"),
    ("Day 2: Run 10 Analytical SQL Queries", "run_queries.py"),
    ("Day 4: Compute Performance Metrics", "compute_metrics.py"),
    ("Day 5: Export Power BI Data Pack", "export_powerbi_pack.py"),
    ("Day 5: Build HTML Dashboard & Exports", "build_dashboard.py"),
    ("Day 6: Fund Recommender Smoke Check", "recommender.py"),
]

DOC_STAGES: list[tuple[str, str]] = [
    ("Day 7: Generate Final_Report.pdf", "generate_final_report.py"),
    ("Day 7: Generate Bluestock_MF_Presentation.pptx", "generate_presentation.py"),
]


def run_stage(label: str, script_name: str) -> float:
    """Execute one Python stage script and raise immediately on failure."""
    script_path = PROJECT_ROOT / script_name
    if not script_path.exists():
        raise FileNotFoundError(f"Pipeline script missing: {script_path}")

    print(f"\n{'=' * 72}")
    print(f"RUNNING: {label} ({script_name})")
    print(f"{'=' * 72}")
    t0 = time.perf_counter()
    result = subprocess.run(
        [sys.executable, str(script_path)],
        cwd=str(PROJECT_ROOT),
        check=False,
    )
    elapsed = time.perf_counter() - t0
    if result.returncode != 0:
        raise RuntimeError(f"Stage failed ({script_name}, exit code {result.returncode})")
    print(f"[OK] {label} finished in {elapsed:.1f}s")
    return elapsed


def main() -> None:
    parser = argparse.ArgumentParser(description="Run Bluestock MF Analytics Pipeline")
    parser.add_argument(
        "--skip-day1",
        action="store_true",
        help="Skip Day 1 ingestion/validation scripts (useful if raw files are unchanged).",
    )
    parser.add_argument(
        "--with-docs",
        action="store_true",
        help="Also regenerate Final_Report.pdf and Bluestock_MF_Presentation.pptx.",
    )
    args = parser.parse_args()

    stages = CORE_STAGES[2:] if args.skip_day1 else list(CORE_STAGES)
    if args.with_docs:
        stages.extend(DOC_STAGES)

    print("BLUESTOCK FINTECH - MUTUAL FUND ANALYTICS MASTER PIPELINE")
    print(f"Python: {sys.executable}")
    print(f"Root  : {PROJECT_ROOT}")
    print(f"Stages: {len(stages)}")

    total_time = 0.0
    for label, script in stages:
        total_time += run_stage(label, script)

    print(f"\n{'=' * 72}")
    print(f"PIPELINE COMPLETE: {len(stages)}/{len(stages)} stages succeeded in {total_time:.1f}s")
    print(f"{'=' * 72}")


if __name__ == "__main__":
    main()
