-- Bluestock Fintech Mutual Fund Analytics Capstone
-- Day 2: 10 Analytical SQL Queries
-- Database: data/db/bluestock_mf.db

-- =====================================================================
-- Q1: Top 5 Mutual Fund Schemes by AUM (with AMC, Category & Plan)
-- =====================================================================
SELECT
    p.amfi_code,
    p.scheme_name,
    p.fund_house,
    p.category,
    p.plan,
    p.aum_crore,
    p.sharpe_ratio
FROM fact_performance AS p
ORDER BY p.aum_crore DESC
LIMIT 5;

-- =====================================================================
-- Q2: Average Monthly NAV Trend (Sample: Top 5 Largest Schemes, 2025)
-- =====================================================================
SELECT
    d.year_month,
    f.scheme_name,
    ROUND(AVG(n.nav), 2) AS avg_nav_inr,
    ROUND(MIN(n.nav), 2) AS min_nav_inr,
    ROUND(MAX(n.nav), 2) AS max_nav_inr
FROM fact_nav AS n
JOIN dim_fund AS f ON n.amfi_code = f.amfi_code
JOIN dim_date AS d ON n.date = d.date_id
WHERE d.year = 2025
  AND n.amfi_code IN (
      SELECT amfi_code FROM fact_performance ORDER BY aum_crore DESC LIMIT 5
  )
GROUP BY d.year_month, f.scheme_name
ORDER BY d.year_month, f.scheme_name;

-- =====================================================================
-- Q3: Annual Industry SIP Inflow & Computed YoY Growth (%)
-- =====================================================================
WITH yearly_sip AS (
    SELECT
        SUBSTR(month, 1, 4)          AS year,
        ROUND(SUM(sip_inflow_crore), 2) AS total_sip_inflow_crore,
        ROUND(AVG(active_sip_accounts_crore), 2) AS avg_active_accounts_crore,
        MAX(sip_aum_lakh_crore)      AS peak_sip_aum_lakh_crore
    FROM fact_sip_industry
    GROUP BY SUBSTR(month, 1, 4)
)
SELECT
    year,
    total_sip_inflow_crore,
    avg_active_accounts_crore,
    peak_sip_aum_lakh_crore,
    ROUND(
        (total_sip_inflow_crore - LAG(total_sip_inflow_crore) OVER (ORDER BY year))
        * 100.0 / LAG(total_sip_inflow_crore) OVER (ORDER BY year),
        2
    ) AS yoy_growth_pct
FROM yearly_sip
ORDER BY year;

-- =====================================================================
-- Q4: Investor Transactions Summary by State (Volume, Total Amount & Avg)
-- =====================================================================
SELECT
    state,
    COUNT(*)                         AS total_transactions,
    COUNT(DISTINCT investor_id)      AS unique_investors,
    ROUND(SUM(amount_inr) / 1e7, 2)  AS total_amount_crore,
    ROUND(AVG(amount_inr), 0)        AS avg_tx_amount_inr
FROM fact_transactions
GROUP BY state
ORDER BY total_amount_crore DESC;

-- =====================================================================
-- Q5: Funds with Expense Ratio < 1.0% (Sorted by Expense Ratio Asc)
-- =====================================================================
SELECT
    f.amfi_code,
    f.scheme_name,
    f.fund_house,
    f.category,
    f.sub_category,
    f.plan,
    f.expense_ratio_pct,
    p.return_3yr_pct,
    p.sharpe_ratio
FROM dim_fund AS f
JOIN fact_performance AS p ON f.amfi_code = p.amfi_code
WHERE f.expense_ratio_pct < 1.0
ORDER BY f.expense_ratio_pct ASC, p.return_3yr_pct DESC;

-- =====================================================================
-- Q6: Latest AMC AUM Ranking & Market Share Among Top 10 Fund Houses
-- =====================================================================
WITH latest_aum AS (
    SELECT *
    FROM fact_aum
    WHERE date = (SELECT MAX(date) FROM fact_aum)
)
SELECT
    date,
    fund_house,
    aum_lakh_crore,
    aum_crore,
    num_schemes,
    ROUND(aum_crore * 100.0 / SUM(aum_crore) OVER (), 2) AS share_of_top10_pct
FROM latest_aum
ORDER BY aum_crore DESC;

-- =====================================================================
-- Q7: Net Category Inflows Summary for FY 2024-25 (Ranked)
-- =====================================================================
SELECT
    category,
    COUNT(*)                        AS months_reported,
    ROUND(SUM(net_inflow_crore), 2) AS total_net_inflow_crore,
    ROUND(AVG(net_inflow_crore), 2) AS avg_monthly_inflow_crore,
    ROUND(MIN(net_inflow_crore), 2) AS worst_month_crore,
    ROUND(MAX(net_inflow_crore), 2) AS best_month_crore
FROM fact_category_inflows
GROUP BY category
ORDER BY total_net_inflow_crore DESC;

-- =====================================================================
-- Q8: Transaction Mix by City Tier (T30 vs B30) and Transaction Type
-- =====================================================================
SELECT
    city_tier,
    transaction_type,
    COUNT(*)                        AS tx_count,
    ROUND(SUM(amount_inr) / 1e7, 2) AS total_amount_crore,
    ROUND(AVG(amount_inr), 0)       AS avg_amount_inr
FROM fact_transactions
GROUP BY city_tier, transaction_type
ORDER BY city_tier, total_amount_crore DESC;

-- =====================================================================
-- Q9: Top 10 Sectors by Total Equity Portfolio Market Value
-- =====================================================================
SELECT
    sector,
    COUNT(DISTINCT amfi_code)      AS schemes_holding,
    COUNT(DISTINCT stock_symbol)   AS distinct_stocks,
    ROUND(SUM(market_value_cr), 2) AS total_market_value_crore,
    ROUND(AVG(weight_pct), 2)      AS avg_weight_pct
FROM fact_portfolio
GROUP BY sector
ORDER BY total_market_value_crore DESC
LIMIT 10;

-- =====================================================================
-- Q10: Best Risk-Adjusted Performer per Category (Highest Sharpe Ratio)
-- =====================================================================
WITH ranked_funds AS (
    SELECT
        p.category,
        p.amfi_code,
        p.scheme_name,
        p.fund_house,
        p.plan,
        p.return_3yr_pct,
        p.alpha,
        p.sharpe_ratio,
        p.sharpe_flag,
        ROW_NUMBER() OVER (PARTITION BY p.category ORDER BY p.sharpe_ratio DESC) AS rn
    FROM fact_performance AS p
)
SELECT
    category,
    amfi_code,
    scheme_name,
    fund_house,
    plan,
    return_3yr_pct,
    alpha,
    sharpe_ratio,
    sharpe_flag
FROM ranked_funds
WHERE rn = 1
ORDER BY sharpe_ratio DESC;
