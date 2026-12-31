# `notebooks/` Folder Guide

All notebooks are executed with saved outputs and charts embedded, reading directly from `data/db/bluestock_mf.db`.

| Notebook | Day | Contents |
|---|---|---|
| `03_eda_analysis.ipynb` | Day 3 | Deep EDA across NAV, AUM, SIP, category inflows, investor demographics, geo/T30-B30, folios, correlation, sectors & fees (17 PNGs + 3 Plotly HTMLs + 10 findings) |
| `04_performance_analytics.ipynb` | Day 4 | Daily/annualised returns, 1Y/3Y CAGR, Sharpe, Sortino, OLS Alpha/Beta vs `NIFTY100`, Max Drawdown, 0–100 Composite Scorecard, benchmark comparison & snapshot reconciliation |
| `05_advanced_analytics.ipynb` | Day 6 | Historical 95%/99% VaR & CVaR, rolling 90-day Sharpe, investor cohorts, SIP continuity (`>35d` flag), live `recommender.py` demo & equity sector HHI |

*(Day 1 exploration and Day 2 cleaning/DB loading live as reproducible Python scripts at the repo root.)*
