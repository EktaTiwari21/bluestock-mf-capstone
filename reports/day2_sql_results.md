# Day 2: SQL Query Results

Executed **10** analytical queries from `sql/queries.sql` against `data/db/bluestock_mf.db`.

## Q1: Top 5 Mutual Fund Schemes by AUM (with AMC, Category & Plan)
*Rows returned: 5*

| amfi_code | scheme_name | fund_house | category | plan | aum_crore | sharpe_ratio |
| --- | --- | --- | --- | --- | --- | --- |
| 148568 | Mirae Asset Emerging Bluechip Fund - Regular - Growth | Mirae Asset MF | Large & Mid Cap | Regular | 49046.0 | 0.91 |
| 120842 | Kotak Emerging Equity Fund - Regular - Growth | Kotak Mahindra MF | Mid Cap | Regular | 47469.0 | 0.96 |
| 118634 | Nippon India Small Cap Fund - Regular - Growth | Nippon India MF | Small Cap | Regular | 43630.0 | 0.81 |
| 149322 | DSP Top 100 Equity Fund - Regular - Growth | DSP Mutual Fund | Large Cap | Regular | 41828.0 | 0.92 |
| 102886 | UTI Mid Cap Fund - Regular - Growth | UTI Mutual Fund | Mid Cap | Regular | 41728.0 | 0.82 |

## Q2: Average Monthly NAV Trend (Sample: Top 5 Largest Schemes, 2025)
*Rows returned: 60*

| year_month | scheme_name | avg_nav_inr | min_nav_inr | max_nav_inr |
| --- | --- | --- | --- | --- |
| 2025-01 | DSP Top 100 Equity Fund - Regular - Growth | 475.69 | 454.25 | 498.61 |
| 2025-01 | Kotak Emerging Equity Fund - Regular - Growth | 70.55 | 65.18 | 74.13 |
| 2025-01 | Mirae Asset Emerging Bluechip Fund - Regular - Growth | 166.69 | 162.02 | 172.52 |
| 2025-01 | Nippon India Small Cap Fund - Regular - Growth | 109.27 | 103.45 | 113.6 |
| 2025-01 | UTI Mid Cap Fund - Regular - Growth | 164.31 | 159.65 | 169.82 |
| 2025-02 | DSP Top 100 Equity Fund - Regular - Growth | 493.26 | 485.66 | 501.57 |
| 2025-02 | Kotak Emerging Equity Fund - Regular - Growth | 68.24 | 65.91 | 71.12 |
| 2025-02 | Mirae Asset Emerging Bluechip Fund - Regular - Growth | 168.84 | 165.22 | 172.9 |
| 2025-02 | Nippon India Small Cap Fund - Regular - Growth | 116.38 | 110.6 | 123.37 |
| 2025-02 | UTI Mid Cap Fund - Regular - Growth | 156.73 | 149.35 | 160.91 |
| 2025-03 | DSP Top 100 Equity Fund - Regular - Growth | 493.97 | 484.65 | 506.23 |
| 2025-03 | Kotak Emerging Equity Fund - Regular - Growth | 71.51 | 67.58 | 75.16 |
| 2025-03 | Mirae Asset Emerging Bluechip Fund - Regular - Growth | 177.24 | 165.48 | 185.27 |
| 2025-03 | Nippon India Small Cap Fund - Regular - Growth | 116.1 | 110.71 | 123.62 |
| 2025-03 | UTI Mid Cap Fund - Regular - Growth | 150.19 | 142.43 | 162.23 |
| 2025-04 | DSP Top 100 Equity Fund - Regular - Growth | 518.06 | 501.05 | 536.91 |
| 2025-04 | Kotak Emerging Equity Fund - Regular - Growth | 74.42 | 72.6 | 75.53 |
| 2025-04 | Mirae Asset Emerging Bluechip Fund - Regular - Growth | 182.32 | 178.72 | 186.97 |
| 2025-04 | Nippon India Small Cap Fund - Regular - Growth | 122.11 | 117.34 | 126.72 |
| 2025-04 | UTI Mid Cap Fund - Regular - Growth | 157.67 | 153.82 | 161.31 |

*Showing top 20 of 60 rows.*

## Q3: Annual Industry SIP Inflow & Computed YoY Growth (%)
*Rows returned: 4*

| year | total_sip_inflow_crore | avg_active_accounts_crore | peak_sip_aum_lakh_crore | yoy_growth_pct |
| --- | --- | --- | --- | --- |
| 2022 | 149437.0 | 5.56 | 5.7 | nan |
| 2023 | 184763.0 | 6.61 | 7.18 | 23.64 |
| 2024 | 269781.0 | 7.89 | 9.7 | 46.01 |
| 2025 | 335740.0 | 8.7 | 15.9 | 24.45 |

## Q4: Investor Transactions Summary by State (Volume, Total Amount & Avg)
*Rows returned: 12*

| state | total_transactions | unique_investors | total_amount_crore | avg_tx_amount_inr |
| --- | --- | --- | --- | --- |
| Punjab | 2965 | 441 | 31.58 | 106503.0 |
| Tamil Nadu | 2806 | 425 | 31.52 | 112323.0 |
| Madhya Pradesh | 2931 | 441 | 30.83 | 105190.0 |
| Rajasthan | 2577 | 413 | 29.86 | 115889.0 |
| Gujarat | 2780 | 433 | 29.84 | 107323.0 |
| West Bengal | 2748 | 422 | 29.72 | 108145.0 |
| Telangana | 2718 | 410 | 29.02 | 106777.0 |
| Delhi | 2677 | 421 | 28.96 | 108193.0 |
| Uttar Pradesh | 2695 | 422 | 28.54 | 105888.0 |
| Haryana | 2736 | 400 | 27.96 | 102206.0 |
| Karnataka | 2621 | 387 | 27.38 | 104446.0 |
| Maharashtra | 2524 | 385 | 26.95 | 106780.0 |

## Q5: Funds with Expense Ratio < 1.0% (Sorted by Expense Ratio Asc)
*Rows returned: 14*

| amfi_code | scheme_name | fund_house | category | sub_category | plan | expense_ratio_pct | return_3yr_pct | sharpe_ratio |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 118636 | Nippon India Gilt Securities Fund - Regular - Growth | Nippon India MF | Debt | Gilt | Regular | 0.55 | 5.31 | 1.33 |
| 100025 | HDFC Short Term Debt Fund - Regular - Growth | HDFC Mutual Fund | Debt | Short Duration | Regular | 0.56 | 7.37 | 1.84 |
| 120844 | Kotak Liquid Fund - Regular - Growth | Kotak Mahindra MF | Debt | Liquid | Regular | 0.6 | 6.18 | 6.18 |
| 119552 | SBI Bluechip Fund - Direct Plan - Growth | SBI Mutual Fund | Equity | Large Cap | Direct | 0.66 | 11.3 | 0.81 |
| 119599 | SBI Small Cap Fund - Direct Plan - Growth | SBI Mutual Fund | Equity | Small Cap | Direct | 0.72 | 23.14 | 0.93 |
| 118633 | Nippon India Large Cap Fund - Direct - Growth | Nippon India MF | Equity | Large Cap | Direct | 0.72 | 12.33 | 0.88 |
| 120507 | ICICI Pru Liquid Fund - Regular - Growth | ICICI Prudential MF | Debt | Liquid | Regular | 0.74 | 7.68 | 7.68 |
| 119093 | Axis Bluechip Fund - Direct - Growth | Axis Mutual Fund | Equity | Large Cap | Direct | 0.75 | 12.14 | 0.87 |
| 119120 | SBI Magnum Gilt Fund - Regular Plan - Growth | SBI Mutual Fund | Debt | Gilt | Regular | 0.77 | 6.07 | 1.52 |
| 125498 | HDFC Mid-Cap Opportunities Fund - Direct - Growth | HDFC Mutual Fund | Equity | Mid Cap | Direct | 0.78 | 15.29 | 0.8 |
| 101208 | ABSL Liquid Fund - Regular - Growth | Aditya Birla Sun Life MF | Debt | Liquid | Regular | 0.79 | 5.14 | 5.14 |
| 120504 | ICICI Pru Bluechip Fund - Direct - Growth | ICICI Prudential MF | Equity | Large Cap | Direct | 0.8 | 14.41 | 1.03 |
| 118635 | Nippon India ETF Nifty 50 BeES | Nippon India MF | Equity | Index/ETF | Direct | 0.89 | 11.77 | 0.91 |
| 125497 | HDFC Top 100 Fund - Direct Plan - Growth | HDFC Mutual Fund | Equity | Large Cap | Direct | 0.92 | 13.38 | 0.96 |

## Q6: Latest AMC AUM Ranking & Market Share Among Top 10 Fund Houses
*Rows returned: 10*

| date | fund_house | aum_lakh_crore | aum_crore | num_schemes | share_of_top10_pct |
| --- | --- | --- | --- | --- | --- |
| 2025-12-31 | SBI Mutual Fund | 12.5 | 1250000.0 | 186 | 19.92 |
| 2025-12-31 | ICICI Prudential MF | 10.74 | 1074000.0 | 216 | 17.12 |
| 2025-12-31 | HDFC Mutual Fund | 9.3 | 930000.0 | 195 | 14.82 |
| 2025-12-31 | Nippon India MF | 7.0 | 700000.0 | 177 | 11.16 |
| 2025-12-31 | Kotak Mahindra MF | 5.8 | 580000.0 | 168 | 9.24 |
| 2025-12-31 | Aditya Birla Sun Life MF | 4.6 | 460000.0 | 199 | 7.33 |
| 2025-12-31 | UTI Mutual Fund | 4.1 | 410000.0 | 142 | 6.53 |
| 2025-12-31 | Axis Mutual Fund | 3.5 | 350000.0 | 95 | 5.58 |
| 2025-12-31 | Mirae Asset MF | 2.9 | 290000.0 | 56 | 4.62 |
| 2025-12-31 | DSP Mutual Fund | 2.3 | 230000.0 | 88 | 3.67 |

## Q7: Net Category Inflows Summary for FY 2024-25 (Ranked)
*Rows returned: 12*

| category | months_reported | total_net_inflow_crore | avg_monthly_inflow_crore | worst_month_crore | best_month_crore |
| --- | --- | --- | --- | --- | --- |
| Liquid | 12 | 451275.0 | 37606.25 | 32374.0 | 41952.0 |
| Sectoral/Thematic | 12 | 103829.0 | 8652.42 | 7397.0 | 10030.0 |
| Flexi Cap | 12 | 63989.0 | 5332.42 | 4478.0 | 6111.0 |
| Large & Mid Cap | 12 | 57752.0 | 4812.67 | 4214.0 | 5556.0 |
| Short Duration | 12 | 55530.0 | 4627.5 | 4033.0 | 5327.0 |
| Mid Cap | 12 | 55312.0 | 4609.33 | 3897.0 | 5300.0 |
| Small Cap | 12 | 46596.0 | 3883.0 | 3256.0 | 4554.0 |
| Hybrid | 12 | 38868.0 | 3239.0 | 2830.0 | 3684.0 |
| Large Cap | 12 | 25633.0 | 2136.08 | 1870.0 | 2574.0 |
| Value/Contra | 12 | 16980.0 | 1415.0 | 1308.0 | 1595.0 |
| Gilt | 12 | 10395.0 | 866.25 | 704.0 | 959.0 |
| ELSS | 12 | 6080.0 | 506.67 | 437.0 | 571.0 |

## Q8: Transaction Mix by City Tier (T30 vs B30) and Transaction Type
*Rows returned: 6*

| city_tier | transaction_type | tx_count | total_amount_crore | avg_amount_inr |
| --- | --- | --- | --- | --- |
| B30 | Lumpsum | 2751 | 70.55 | 256457.0 |
| B30 | Redemption | 1715 | 42.45 | 247526.0 |
| B30 | SIP | 6593 | 7.23 | 10967.0 |
| T30 | Lumpsum | 5344 | 135.43 | 253426.0 |
| T30 | Redemption | 3252 | 82.0 | 252158.0 |
| T30 | SIP | 13123 | 14.49 | 11044.0 |

## Q9: Top 10 Sectors by Total Equity Portfolio Market Value
*Rows returned: 10*

| sector | schemes_holding | distinct_stocks | total_market_value_crore | avg_weight_pct |
| --- | --- | --- | --- | --- |
| Banking | 30 | 6 | 62840.29 | 10.87 |
| IT | 27 | 4 | 38477.11 | 11.39 |
| Pharma | 22 | 4 | 34606.1 | 10.72 |
| Automobile | 26 | 3 | 34296.97 | 9.81 |
| Utilities | 19 | 2 | 25108.63 | 11.06 |
| Infrastructure | 18 | 2 | 22433.39 | 8.73 |
| FMCG | 19 | 2 | 21151.15 | 10.91 |
| Telecom | 15 | 1 | 16051.45 | 9.71 |
| Energy | 13 | 1 | 15286.54 | 9.07 |
| Diversified | 14 | 1 | 13897.79 | 12.09 |

## Q10: Best Risk-Adjusted Performer per Category (Highest Sharpe Ratio)
*Rows returned: 12*

| category | amfi_code | scheme_name | fund_house | plan | return_3yr_pct | alpha | sharpe_ratio | sharpe_flag |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Liquid | 120507 | ICICI Pru Liquid Fund - Regular - Growth | ICICI Prudential MF | Regular | 7.68 | 1.85 | 7.68 | HIGH_OUTLIER |
| Short Duration | 100025 | HDFC Short Term Debt Fund - Regular - Growth | HDFC Mutual Fund | Regular | 7.37 | 1.98 | 1.84 | NORMAL |
| Gilt | 119120 | SBI Magnum Gilt Fund - Regular Plan - Growth | SBI Mutual Fund | Regular | 6.07 | 1.6 | 1.52 | NORMAL |
| Large Cap | 100016 | HDFC Top 100 Fund - Regular Plan - Growth | HDFC Mutual Fund | Regular | 14.84 | 0.78 | 1.06 | NORMAL |
| Flexi Cap | 120843 | Kotak Flexicap Fund - Regular - Growth | Kotak Mahindra MF | Regular | 15.65 | 1.85 | 0.98 | NORMAL |
| Value | 120506 | ICICI Pru Value Discovery Fund - Regular - Growth | ICICI Prudential MF | Regular | 14.76 | 0.55 | 0.98 | NORMAL |
| Mid Cap | 120842 | Kotak Emerging Equity Fund - Regular - Growth | Kotak Mahindra MF | Regular | 18.23 | 1.91 | 0.96 | NORMAL |
| Small Cap | 119598 | SBI Small Cap Fund - Regular Plan - Growth | SBI Mutual Fund | Regular | 23.39 | 1.23 | 0.94 | NORMAL |
| Index | 102885 | UTI Nifty 50 Index Fund - Regular - Growth | UTI Mutual Fund | Regular | 12.1 | 0.93 | 0.93 | NORMAL |
| Index/ETF | 118635 | Nippon India ETF Nifty 50 BeES | Nippon India MF | Direct | 11.77 | 1.8 | 0.91 | NORMAL |
| Large & Mid Cap | 148568 | Mirae Asset Emerging Bluechip Fund - Regular - Growth | Mirae Asset MF | Regular | 14.56 | 1.7 | 0.91 | NORMAL |
| ELSS | 148569 | Mirae Asset Tax Saver Fund - Regular - Growth | Mirae Asset MF | Regular | 13.58 | 0.54 | 0.8 | NORMAL |

