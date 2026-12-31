# Bluestock Fintech — Mutual Fund Analytics Platform

An end-to-end **data engineering, ETL pipeline, relational analytics, risk modeling, and interactive BI dashboard** capstone project tracking **40 Indian mutual fund schemes** across **10 major AMCs** (`2022–2026`).

> **Disclaimer:** All data is sourced from publicly available information published by AMFI India, NSE, BSE, and open APIs (`mfapi.in`). Prepared for educational purposes only — does not constitute financial advice. Mutual fund investments are subject to market risks.

---

## Key Industry Highlights Embedded
- **Industry AUM (Dec 2025):** ₹81.0 lakh crore (Top-10 AMCs: ₹62.74L Cr; SBI MF #1 at ₹12.50L Cr)
- **Monthly SIP Inflow (Dec 2025):** ₹31,002 crore (+169.2% vs Jan 2022) across 9.35 Cr active SIP accounts
- **Total Folios (Dec 2025):** 26.12 crore (+97.0% vs 13.26 Cr in Jan 2022)
- **Transaction Volume:** 32,778 transactions across 5,000 investors (`T30` & `B30` cities, 12 states)
- **Daily NAV & Benchmarks:** 46,000 NAV rows + 8,050 benchmark rows (`1,150` exact trading days)

---

## Project Structure

```text
bluestock-mf-capstone/
├── data/
│   ├── raw/                  # 10 provided CSVs + 6 live mfapi.in CSVs (immutable)
│   ├── processed/            # 10 cleaned CSVs + performance/ + advanced/ outputs
│   └── db/                   # bluestock_mf.db (SQLite, git-ignored; rebuilt via loader)
├── notebooks/
│   ├── 03_eda_analysis.ipynb            # Day 3: EDA + 17 charts + 10 findings
│   ├── 04_performance_analytics.ipynb   # Day 4: CAGR, Sharpe, Sortino, Alpha/Beta, Scorecard
│   └── 05_advanced_analytics.ipynb      # Day 6: VaR/CVaR, Rolling Sharpe, Cohorts, SIP, HHI
├── sql/
│   ├── schema.sql            # 11-table Star Schema DDL (PKs, FKs, CHECKs, indexes)
│   └── queries.sql           # 10 analytical SQL queries
├── dashboard/
│   ├── powerbi/              # Bluestock_Theme.json + 12 Power BI-ready CSVs
│   ├── exports/              # 4 executive 16:9 dashboard page PNGs
│   ├── POWERBI_BUILD_GUIDE.md
│   ├── bluestock_mf_dashboard.html      # Offline 4-page interactive Plotly.js dashboard
│   └── Dashboard.pdf                    # 4-page landscape executive PDF
├── reports/
│   ├── charts/               # Exported PNG/HTML charts (eda/, performance/, advanced/)
│   ├── Final_Report.pdf                 # 18-page comprehensive capstone report
│   ├── Bluestock_MF_Presentation.pptx   # 12-slide presentation deck
│   ├── day1_data_quality_summary.txt
│   ├── day2_cleaning_report.txt
│   └── day2_sql_results.md
├── data_ingestion.py         # Day 1: Inspect all 10 raw CSV datasets
├── live_nav_fetch.py         # Day 1: Fetch live NAVs from mfapi.in API
├── day1_validation.py        # Day 1: Fund master exploration & AMFI code checks
├── data_cleaning.py          # Day 2: Defensive cleaning & validation pipeline
├── load_database.py          # Day 2: Build SQLite star schema via SQLAlchemy
├── run_queries.py            # Day 2: Execute sql/queries.sql & export Markdown
├── compute_metrics.py        # Day 4: Performance/risk metrics & composite scorecard
├── export_powerbi_pack.py    # Day 5: Export 12 clean CSVs for Power BI Desktop
├── build_dashboard.py        # Day 5: Build standalone HTML dashboard, PDF & PNGs
├── recommender.py            # Day 6: Risk-appetite mutual fund recommender (CLI + API)
├── generate_final_report.py  # Day 7: Build 18-page Final_Report.pdf (Matplotlib/Pillow)
├── generate_presentation.py  # Day 7: Build 12-slide Bluestock_MF_Presentation.pptx
├── run_pipeline.py           # Day 7: Master end-to-end runner
├── data_dictionary.md        # Complete schema, column & unit reference
├── requirements.txt
└── README.md
```

---

## Setup Instructions

```powershell
# 1. Create and activate virtual environment
python -m venv .venv
.venv\Scripts\Activate.ps1

# 2. Install dependencies
pip install -r requirements.txt
```

---

## How to Run the ETL & Analytics Pipeline

Run everything end-to-end in one command (rebuilds `data/processed/`, `data/db/bluestock_mf.db`, SQL results, performance CSVs, Power BI data pack, and dashboards):

```powershell
python run_pipeline.py
```

Useful flags:
```powershell
python run_pipeline.py --skip-day1   # Start from Day 2 cleaning
python run_pipeline.py --with-docs   # Also regenerate Final_Report.pdf & .pptx
```

Individual tools:
```powershell
# Risk-based fund recommendations (Low / Moderate / High)
python recommender.py --risk Moderate --top 3

# Execute notebooks interactively
jupyter lab notebooks/
```

---

## How to Open the Dashboards & Reports

- **Interactive Web Dashboard (instant, offline):** Double-click `dashboard/bluestock_mf_dashboard.html` in any browser. Features 4 pages, live dropdown slicers, fund-vs-benchmark selector, and a click-to-sort scorecard table.
- **Executive Dashboard PDF:** Open `dashboard/Dashboard.pdf` (4 landscape pages).
- **Power BI Desktop (`.pbix`):** Open `dashboard/powerbi/data/bluestock_mf_dashboard.pbix` (built using `dashboard/POWERBI_BUILD_GUIDE.md`, `dashboard/powerbi/Bluestock_Theme.json`, and the 12 CSVs in `dashboard/powerbi/data/`).
- **Final Report:** `reports/Final_Report.pdf` (18 pages).
- **Slide Deck:** `reports/Bluestock_MF_Presentation.pptx` (12 slides).

---

## Key Analytical Findings & Transparent Limitations

- **#1 Composite Scorecard Scheme:** Mirae Asset Large Cap Fund (R) — **84.75 / 100** (3Y CAGR 31.50%, Sharpe 1.448, Max DD -11.27%).
- **Tail Risk (95% VaR):** Highest in SBI Small Cap (D) at `-2.69%` daily (`CVaR -3.24%`); lowest in ICICI Pru Liquid (R) at `-0.02%`.
- **Sector Concentration:** Banking accounts for **19.3%** of total equity portfolio market value; 4 of 34 equity schemes exceed HHI `2,500`.
- **Documented Data Limitations:**
  1. 5 of 6 `mfapi.in` AMFI codes listed in the brief resolve to different live schemes; live CSVs remain isolated in `data/raw/`.
  2. Daily NAV and benchmark series were simulated independently (`r ∈ [-0.09, 0.07]`, OLS `Beta ≈ 0`), and NAV-computed 3Y CAGR diverges from the provided snapshot (`9.20% pts` mean |diff|).
  3. `fact_nav` covers ~4.56 years, so 5Y NAV-based CAGR is reported as `NaN` alongside the reference snapshot value.
  4. Synthetic SIP transaction dates are randomly spaced over 17 months, inflating `>35d` gap flags.
  5. Three Liquid funds carry `HIGH_OUTLIER` Sharpe ratios (`>3.0`) in the provided snapshot due to ultra-low volatility.

---

**Prepared By:** Intern / Data Analyst — Bluestock Fintech | **Date:** June 2026
