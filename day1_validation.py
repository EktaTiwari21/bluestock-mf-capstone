"""Day 1: Explore fund master metadata and validate AMFI code coverage.

Checks unique fund houses, categories, sub-categories, and risk grades in
``01_fund_master.csv``, confirms every AMFI code exists in
``02_nav_history.csv``, and appends results to
``reports/day1_data_quality_summary.txt``.
"""

import pandas as pd
from pathlib import Path

root = Path(__file__).resolve().parent
raw = root / "data" / "raw"

master = pd.read_csv(raw / "01_fund_master.csv")
nav = pd.read_csv(raw / "02_nav_history.csv")

print("\nUNIQUE FUND HOUSES")
print(master["fund_house"].unique())

print("\nUNIQUE CATEGORIES")
print(master["category"].unique())

print("\nUNIQUE SUB-CATEGORIES")
print(master["sub_category"].unique())

print("\nUNIQUE RISK CATEGORIES")
print(master["risk_category"].unique())

# Validate AMFI codes
master_codes = set(master["amfi_code"].astype(str).str.strip())
nav_codes = set(nav["amfi_code"].astype(str).str.strip())

missing_codes = master_codes - nav_codes
extra_codes = nav_codes - master_codes

print("\nAMFI CODE VALIDATION")
print("Master schemes:", len(master_codes))
print("NAV schemes:", len(nav_codes))
print("Missing from NAV:", missing_codes)
print("Extra in NAV:", extra_codes)

# Append validation results to the report
report_path = root / "reports" / "day1_data_quality_summary.txt"

with open(report_path, "a", encoding="utf-8") as f:
    f.write("\n\nFUND MASTER EXPLORATION\n")
    f.write(f"Fund houses: {master['fund_house'].nunique()}\n")
    f.write(f"Categories: {master['category'].nunique()}\n")
    f.write(f"Sub-categories: {master['sub_category'].nunique()}\n")
    f.write(f"Risk categories: {master['risk_category'].nunique()}\n")

    f.write("\nAMFI CODE VALIDATION\n")
    f.write(f"Master schemes: {len(master_codes)}\n")
    f.write(f"NAV schemes: {len(nav_codes)}\n")
    f.write(f"Missing codes: {missing_codes}\n")
    f.write(f"Extra codes: {extra_codes}\n")

print("\nValidation report updated.")
