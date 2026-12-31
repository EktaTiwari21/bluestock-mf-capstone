# `dashboard/` Folder Guide

- **`bluestock_mf_dashboard.html`** — Standalone, offline-ready 4-page interactive Plotly.js dashboard (Industry Overview, Fund Performance, Investor Analytics, SIP & Market Trends) with dynamic dropdown slicers and a sortable scorecard table. Double-click to open in any browser.
- **`Dashboard.pdf`** — 4-page landscape executive PDF snapshot.
- **`exports/`** — 4 crisp 16:9 PNG screenshots (`page1_industry_overview.png` through `page4_sip_market_trends.png`).
- **`powerbi/`** — Power BI Desktop build pack (`Bluestock_Theme.json` + 12 clean import CSVs in `powerbi/data/`).
- **`POWERBI_BUILD_GUIDE.md`** — Step-by-step guide with star-schema relationships, 11 DAX measures, and visual layouts to build `bluestock_mf_dashboard.pbix` in Power BI Desktop.

Regenerate exports via:
```powershell
python export_powerbi_pack.py
python build_dashboard.py
```
