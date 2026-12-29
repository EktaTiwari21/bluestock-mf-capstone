# Power BI Desktop Build Guide — Bluestock Mutual Fund Dashboard

Everything you need to build `dashboard/bluestock_mf_dashboard.pbix` cleanly in **Power BI Desktop** in ~20–30 minutes without needing any ODBC drivers.

---

## Step 1: Import Data Pack & Theme

1. Open **Power BI Desktop** → **Blank Report**.
2. **Apply Bluestock Theme:** `View` → `Themes` dropdown → **Browse for themes** → select `dashboard/powerbi/Bluestock_Theme.json`.
3. **Import all 12 CSVs** from `dashboard/powerbi/data/` (`Home` → `Get Data` → `Folder` → point to `dashboard/powerbi/data/` — or import each CSV via `Text/CSV`):
   - `dim_fund.csv`, `dim_date.csv`
   - `fact_nav.csv`, `fact_transactions.csv`, `fact_performance.csv`, `fact_scorecard.csv`, `fact_portfolio.csv`, `fact_aum.csv`, `fact_sip_industry.csv`, `fact_category_inflows.csv`, `fact_folio_count.csv`, `fact_benchmarks.csv`
4. **Power Query type check (important!):**
   - Set `amfi_code` to **Text** (not Whole Number!) in every table that has it.
   - Set `date`, `transaction_date`, `launch_date`, `portfolio_date`, `date_id` to **Date**.
   - Click **Close & Apply**.
   - Right-click `dim_date` → **Mark as date table** → select `date_id`.

---

## Step 2: Configure Star-Schema Relationships (*Model View*)

```mermaid
flowchart LR
    DF[dim_fund.amfi_code] --> FN[fact_nav.amfi_code]
    DF --> FT[fact_transactions.amfi_code]
    DF --> FP[fact_performance.amfi_code]
    DF --> FS[fact_scorecard.amfi_code]
    DF --> FPO[fact_portfolio.amfi_code]
    DD[dim_date.date_id] --> FN2[fact_nav.date]
    DD --> FT2[fact_transactions.transaction_date]
    DD --> FA[fact_aum.date]
    DD --> FB[fact_benchmarks.date]
    DD --> FPO2[fact_portfolio.portfolio_date]
```

| From (1-side) | To (*-side) | Cardinality | Cross-filter |
|---|---|---|---|
| `dim_fund[amfi_code]` | `fact_nav[amfi_code]` | `1 : *` | Single |
| `dim_fund[amfi_code]` | `fact_transactions[amfi_code]` | `1 : *` | Single |
| `dim_fund[amfi_code]` | `fact_performance[amfi_code]` | `1 : 1` | Both |
| `dim_fund[amfi_code]` | `fact_scorecard[amfi_code]` | `1 : 1` | Both |
| `dim_fund[amfi_code]` | `fact_portfolio[amfi_code]` | `1 : *` | Single |
| `dim_date[date_id]` | `fact_nav[date]` | `1 : *` | Single |
| `dim_date[date_id]` | `fact_transactions[transaction_date]` | `1 : *` | Single |
| `dim_date[date_id]` | `fact_aum[date]` | `1 : *` | Single |
| `dim_date[date_id]` | `fact_benchmarks[date]` | `1 : *` | Single |
| `dim_date[date_id]` | `fact_portfolio[portfolio_date]` | `1 : *` | Single |

*(Optional: Add a calculated column `MonthDate = DATE(LEFT([month],4), RIGHT([month],2), 1)` on `fact_sip_industry`, `fact_category_inflows`, and `fact_folio_count` and relate to `dim_date[date_id]`.)*

---

## Step 3: Create DAX Measures Table (`_Measures`)

Click `Home` → `Enter Data` → name it `_Measures` → add these measures:

```dax
Top10 AMC AUM (L Cr) =
VAR MaxDt = MAX(fact_aum[date])
RETURN CALCULATE(SUM(fact_aum[aum_lakh_crore]), fact_aum[date] = MaxDt)

Industry AUM Display = 81.0

Latest SIP Inflow (Cr) =
VAR MaxMo = MAX(fact_sip_industry[month])
RETURN CALCULATE(SUM(fact_sip_industry[sip_inflow_crore]), fact_sip_industry[month] = MaxMo)

Latest Folios (Cr) =
VAR MaxMo = MAX(fact_folio_count[month])
RETURN CALCULATE(SUM(fact_folio_count[total_folios_crore]), fact_folio_count[month] = MaxMo)

SIP Accounts YoY % =
VAR MaxMo = MAX(fact_sip_industry[month])
VAR CurrAcct = CALCULATE(MAX(fact_sip_industry[active_sip_accounts_crore]), fact_sip_industry[month] = MaxMo)
VAR PrevYear = FORMAT(VALUE(LEFT(MaxMo,4)) - 1, "0000") & RIGHT(MaxMo, 3)
VAR PrevAcct = CALCULATE(MAX(fact_sip_industry[active_sip_accounts_crore]), fact_sip_industry[month] = PrevYear)
RETURN DIVIDE(CurrAcct - PrevAcct, PrevAcct)

Total Tx Amount (Cr) = DIVIDE(SUM(fact_transactions[amount_inr]), 10000000)

Avg SIP Ticket (INR) =
CALCULATE(AVERAGE(fact_transactions[amount_inr]), fact_transactions[transaction_type] = "SIP")

T30 Value Share % =
DIVIDE(
    CALCULATE(SUM(fact_transactions[amount_inr]), fact_transactions[city_tier] = "T30"),
    SUM(fact_transactions[amount_inr])
)

Avg Composite Score = AVERAGE(fact_scorecard[composite_score])

Indexed NAV (Base 100) =
VAR FirstDate = CALCULATE(MIN(fact_nav[date]), ALLSELECTED(dim_date))
VAR BaseNav = CALCULATE(AVERAGE(fact_nav[nav]), dim_date[date_id] = FirstDate)
RETURN DIVIDE(AVERAGE(fact_nav[nav]), BaseNav) * 100

Indexed Benchmark (Base 100) =
VAR FirstDate = CALCULATE(MIN(fact_benchmarks[date]), ALLSELECTED(dim_date))
VAR BaseVal = CALCULATE(AVERAGE(fact_benchmarks[close_value]), dim_date[date_id] = FirstDate)
RETURN DIVIDE(AVERAGE(fact_benchmarks[close_value]), BaseVal) * 100
```

---

## Step 4: Build the 4 Interactive Pages (16:9 Canvas)

### Page 1 — Industry Overview
- **Slicers (top/left bar):** `dim_date[year]`, `fact_aum[fund_house]`
- **4 KPI Cards:** `Industry AUM Display` (`₹81.0L Cr`), `Latest SIP Inflow (Cr)` (`₹31,002 Cr`), `Latest Folios (Cr)` (`26.12 Cr`), Distinct count of `dim_fund[amfi_code]` (`40 Tracked / 1,908 Industry`)
- **Line Chart:** `dim_date[date_id]` vs `SUM(fact_aum[aum_lakh_crore])` (Top-10 AMC AUM trajectory 2022–2025)
- **Clustered Bar Chart:** `fact_aum[fund_house]` vs `[Top10 AMC AUM (L Cr)]`
- **Area Chart:** `fact_folio_count[month]` vs Equity / Debt / Hybrid / Others folios

### Page 2 — Fund Performance
- **Slicers:** `dim_fund[fund_house]`, `dim_fund[sub_category]`, `dim_fund[plan]`
- **Scatter Plot:** X = `fact_scorecard[cagr_3yr_pct]`, Y = `fact_scorecard[annualised_volatility_pct]`, Size = `fact_scorecard[aum_crore]`, Legend = `dim_fund[category]`, Details = `dim_fund[scheme_name]`
- **Table (Sortable Scorecard):** `overall_rank`, `scheme_name`, `fund_house`, `sub_category`, `plan`, `cagr_3yr_pct`, `sharpe_ratio`, `alpha_ann_pct`, `max_drawdown_pct`, `expense_ratio_pct`, `composite_score` (add conditional formatting data bars on `composite_score`!)
- **Line Chart (Drill-through target):** `dim_date[date_id]` vs `[Indexed NAV (Base 100)]` + `[Indexed Benchmark (Base 100)]` (filter benchmark to `NIFTY100`)

### Page 3 — Investor Analytics
- **Slicers:** `fact_transactions[state]`, `fact_transactions[age_group]`, `fact_transactions[city_tier]`
- **Horizontal Bar Chart:** `fact_transactions[state]` vs `[Total Tx Amount (Cr)]`
- **Donut Chart:** `fact_transactions[transaction_type]` vs `[Total Tx Amount (Cr)]`
- **Clustered Column Chart:** `fact_transactions[age_group]` vs `[Avg SIP Ticket (INR)]`
- **Line Chart:** `dim_date[year_month]` vs `COUNT(fact_transactions[tx_id])`

### Page 4 — SIP & Market Trends
- **Slicers:** `dim_date[year]`, `fact_category_inflows[category]`
- **Line and Clustered Column Chart (Dual-Axis):** Column = `SUM(fact_sip_industry[sip_inflow_crore])`, Line = `AVERAGE(fact_benchmarks[close_value])` filtered to `NIFTY50`
- **Matrix (Heatmap):** Rows = `fact_category_inflows[category]`, Columns = `fact_category_inflows[month]`, Values = `SUM(fact_category_inflows[net_inflow_crore])` with background color scale
- **Bar Chart:** Top 5 `category` by `net_inflow_crore` (FY 2024–25)
- **KPI Card:** `[SIP Accounts YoY %]`

---

## Step 5: Tooltips, Drill-Through & Export

1. Right-click **Page 2's NAV line chart** (or create a dedicated hidden tab `Fund Detail`) → drag `dim_fund[scheme_name]` into **Drill-through** wells so users can right-click any row in the Scorecard table to inspect that fund!
2. Save as: `dashboard/bluestock_mf_dashboard.pbix`.
3. Export PDF: `File` → `Export` → `Export to PDF` (save to `dashboard/PowerBI_Dashboard.pdf`).
4. Optional publish (Day 7): `Home` → `Publish` → Power BI Service (free workspace).

> Note: A ready-to-open interactive HTML dashboard (`dashboard/bluestock_mf_dashboard.html`), 4 executive PNG screenshots (`dashboard/exports/`), and `dashboard/Dashboard.pdf` are already generated so you can compare/present immediately while customizing the `.pbix`.
