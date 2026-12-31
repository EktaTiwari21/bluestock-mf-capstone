# `sql/` Folder Guide

- **`schema.sql`** — Complete SQLite Star Schema DDL defining **11 tables** (2 dimensions: `dim_fund`, `dim_date`; 9 facts: `fact_nav`, `fact_transactions`, `fact_performance`, `fact_portfolio`, `fact_aum`, `fact_sip_industry`, `fact_category_inflows`, `fact_folio_count`, `fact_benchmarks`), primary/foreign keys, `CHECK` constraints, and 12 performance indexes.
- **`queries.sql`** — 10 analytical SQL queries (`Q1`–`Q10`) covering top funds by AUM, monthly NAV trends, SIP YoY growth, state transactions, low-expense funds, AMC share, FY 2024–25 category inflows, T30/B30 mix, top equity sectors, and category Sharpe leaders.

Run all queries and export Markdown results:
```powershell
python run_queries.py
```
Results are saved to `reports/day2_sql_results.md`.
