"""Day 5: Build the 4-page interactive HTML dashboard + PDF/PNG executive exports.

Generates from ``data/db/bluestock_mf.db`` and Day 4 ``fund_scorecard.csv``:
  1. ``dashboard/bluestock_mf_dashboard.html`` (standalone offline-ready 4-page
     interactive Plotly.js dashboard with dynamic slicers & sortable scorecard)
  2. ``dashboard/exports/page1_industry_overview.png``
  3. ``dashboard/exports/page2_fund_performance.png``
  4. ``dashboard/exports/page3_investor_analytics.png``
  5. ``dashboard/exports/page4_sip_market_trends.png``
  6. ``dashboard/Dashboard.pdf`` (4-page landscape executive PDF)
"""

from pathlib import Path
import json
import sqlite3
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
import matplotlib.patches as mpatches
import matplotlib.ticker as mticker
import matplotlib.dates as mdates
import seaborn as sns
from PIL import Image
import plotly.offline

PROJECT_ROOT = Path(__file__).resolve().parent
DB_PATH = PROJECT_ROOT / "data" / "db" / "bluestock_mf.db"
SCORECARD_PATH = PROJECT_ROOT / "data" / "processed" / "performance" / "fund_scorecard.csv"
DASH_DIR = PROJECT_ROOT / "dashboard"
EXPORT_DIR = DASH_DIR / "exports"
HTML_PATH = DASH_DIR / "bluestock_mf_dashboard.html"
PDF_PATH = DASH_DIR / "Dashboard.pdf"

# Bluestock Fintech Brand Palette
NAVY = "#0F2B5B"
BLUE = "#1D5B9E"
TEAL = "#0D9488"
AMBER = "#D97706"
CORAL = "#DC2626"
INDIGO = "#4F46E5"
SLATE = "#64748B"
BG = "#F1F5F9"
CARD_BG = "#FFFFFF"


def load_data() -> dict[str, pd.DataFrame]:
    """Load all tables required for the 4-page dashboard."""
    with sqlite3.connect(DB_PATH) as conn:
        data = {
            "dim_fund": pd.read_sql("SELECT * FROM dim_fund", conn),
            "fact_nav": pd.read_sql("SELECT * FROM fact_nav ORDER BY amfi_code, date", conn),
            "fact_tx": pd.read_sql("SELECT * FROM fact_transactions", conn),
            "fact_aum": pd.read_sql("SELECT * FROM fact_aum ORDER BY date, fund_house", conn),
            "fact_sip": pd.read_sql("SELECT * FROM fact_sip_industry ORDER BY month", conn),
            "fact_cat_in": pd.read_sql("SELECT * FROM fact_category_inflows ORDER BY month, category", conn),
            "fact_folio": pd.read_sql("SELECT * FROM fact_folio_count ORDER BY month", conn),
            "fact_bench": pd.read_sql("SELECT * FROM fact_benchmarks ORDER BY index_name, date", conn),
        }
    data["scorecard"] = pd.read_csv(SCORECARD_PATH, dtype={"amfi_code": str})
    return data


def _add_page_header(fig: plt.Figure, title: str, subtitle: str, page_num: int) -> None:
    """Draw a clean executive Bluestock header bar across a 16:9 canvas."""
    rect = mpatches.Rectangle((0.0, 0.91), 1.0, 0.09, transform=fig.transFigure, facecolor=NAVY, edgecolor="none", zorder=0)
    fig.patches.append(rect)
    fig.text(0.025, 0.96, f"BLUESTOCK FINTECH  |  {title}", fontsize=15.5, fontweight="bold", color="white", va="center")
    fig.text(0.025, 0.928, subtitle, fontsize=9.2, color="#CBD5E1", va="center")
    fig.text(0.975, 0.955, f"Page {page_num} of 4", fontsize=10, fontweight="bold", color="#93C5FD", ha="right", va="center")
    fig.text(0.025, 0.012, "Source: Bluestock Mutual Fund Analytics DB (AMFI, mfapi.in, NSE/BSE public data) | Educational Capstone Project", fontsize=7.5, color=SLATE, style="italic")


def _add_kpi_card(fig: plt.Figure, x: float, y: float, w: float, h: float, label: str, value: str, sub: str, accent: str = BLUE) -> None:
    """Draw a styled KPI card rectangle."""
    card = mpatches.FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.004,rounding_size=0.01",
                                   transform=fig.transFigure, facecolor=CARD_BG, edgecolor="#E2E8F0", linewidth=1.1)
    fig.patches.append(card)
    stripe = mpatches.Rectangle((x, y + h - 0.008), w, 0.008, transform=fig.transFigure, facecolor=accent, edgecolor="none")
    fig.patches.append(stripe)
    fig.text(x + 0.012, y + h - 0.030, label.upper(), fontsize=8.0, fontweight="bold", color=SLATE, va="center")
    fig.text(x + 0.012, y + h * 0.44, value, fontsize=17.5, fontweight="bold", color=NAVY, va="center")
    fig.text(x + 0.012, y + 0.018, sub, fontsize=7.8, color=TEAL if "+" in sub or "Peak" in sub else SLATE, va="center")


def _style_ax(ax: plt.Axes, title: str) -> None:
    ax.set_facecolor(CARD_BG)
    ax.set_title(title, fontsize=10.5, fontweight="bold", color=NAVY, loc="left", pad=8)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#CBD5E1")
    ax.spines["bottom"].set_color("#CBD5E1")
    ax.grid(True, linestyle="-", alpha=0.45, color="#CBD5E1")
    ax.tick_params(labelsize=8.2, colors="#334155")


def build_static_exports(d: dict[str, pd.DataFrame]) -> list[Path]:
    """Render 4 crisp 16:9 PNG dashboard pages and bundle into Dashboard.pdf."""
    EXPORT_DIR.mkdir(parents=True, exist_ok=True)
    plt.rcParams["font.family"] = "DejaVu Sans"
    page_paths: list[Path] = []

    fact_aum = d["fact_aum"].copy()
    fact_aum["date"] = pd.to_datetime(fact_aum["date"])
    fact_sip = d["fact_sip"].copy()
    fact_sip["month_dt"] = pd.to_datetime(fact_sip["month"] + "-01")
    fact_folio = d["fact_folio"].copy()
    fact_folio["month_dt"] = pd.to_datetime(fact_folio["month"] + "-01")
    fact_tx = d["fact_tx"].copy()
    fact_tx["transaction_date"] = pd.to_datetime(fact_tx["transaction_date"])
    fact_bench = d["fact_bench"].copy()
    fact_bench["date"] = pd.to_datetime(fact_bench["date"])
    fact_nav = d["fact_nav"].copy()
    fact_nav["date"] = pd.to_datetime(fact_nav["date"])
    fact_cat_in = d["fact_cat_in"].copy()
    sc = d["scorecard"].copy()

    # ---------- PAGE 1: Industry Overview ----------
    fig = plt.figure(figsize=(16, 9), facecolor=BG)
    _add_page_header(fig, "Industry Overview", "Macro AUM growth, Top-10 AMC leadership, SIP scale & folio expansion (2022–2025)", 1)
    latest_sip = fact_sip.iloc[-1]
    latest_fol = fact_folio.iloc[-1]
    latest_aum_dt = fact_aum["date"].max()
    top10_aum_sum = fact_aum[fact_aum["date"] == latest_aum_dt]["aum_lakh_crore"].sum()
    _add_kpi_card(fig, 0.025, 0.77, 0.225, 0.115, "Industry AUM (Dec 2025)", "₹81.0L Cr", f"Top-10 AMCs: ₹{top10_aum_sum:.2f}L Cr", NAVY)
    _add_kpi_card(fig, 0.267, 0.77, 0.225, 0.115, "Monthly SIP Inflow", f"₹{latest_sip['sip_inflow_crore']:,.0f} Cr", "Peak All-Time High (Dec 2025)", TEAL)
    _add_kpi_card(fig, 0.509, 0.77, 0.225, 0.115, "Total Industry Folios", f"{latest_fol['total_folios_crore']:.2f} Cr", "+97.0% vs Jan 2022 (13.26 Cr)", BLUE)
    _add_kpi_card(fig, 0.751, 0.77, 0.224, 0.115, "Industry Schemes", "1,908", "40 schemes tracked across 10 AMCs", AMBER)

    gs = gridspec.GridSpec(2, 2, left=0.055, right=0.965, top=0.72, bottom=0.075, wspace=0.25, hspace=0.35)
    ax1 = fig.add_subplot(gs[0, 0])
    aum_tot = fact_aum.groupby("date")["aum_lakh_crore"].sum()
    ax1.fill_between(aum_tot.index, aum_tot.values, color="#DBEAFE", alpha=0.65)
    ax1.plot(aum_tot.index, aum_tot.values, color=NAVY, lw=2.3, marker="o", ms=4.5)
    _style_ax(ax1, "Top-10 AMC Combined AUM (₹ Lakh Crore)")
    ax1.xaxis.set_major_formatter(mdates.DateFormatter("%b '%y"))

    ax2 = fig.add_subplot(gs[0, 1])
    lat_amc = fact_aum[fact_aum["date"] == latest_aum_dt].sort_values("aum_lakh_crore", ascending=True)
    short_n = lat_amc["fund_house"].str.replace(" Mutual Fund", "", regex=False).str.replace(" MF", "", regex=False)
    bars = ax2.barh(short_n, lat_amc["aum_lakh_crore"], color=[NAVY if "SBI" in x else BLUE for x in lat_amc["fund_house"]], height=0.65)
    for b, v in zip(bars, lat_amc["aum_lakh_crore"]):
        ax2.text(v + 0.18, b.get_y() + b.get_height()/2, f"₹{v:.1f}L", va="center", fontsize=7.5, fontweight="bold")
    ax2.set_xlim(0, lat_amc["aum_lakh_crore"].max() * 1.18)
    _style_ax(ax2, "AUM by Fund House — Dec 2025 (₹ Lakh Cr)")

    ax3 = fig.add_subplot(gs[1, :])
    ax3.stackplot(fact_folio["month_dt"], fact_folio["equity_folios_crore"], fact_folio["debt_folios_crore"],
                  fact_folio["hybrid_folios_crore"], fact_folio["others_folios_crore"],
                  labels=["Equity", "Debt", "Hybrid", "Others"], colors=[BLUE, TEAL, AMBER, "#94A3B8"], alpha=0.82)
    ax3.plot(fact_folio["month_dt"], fact_folio["total_folios_crore"], color=NAVY, lw=2.2, marker="o", ms=3.5, label="Total Folios")
    _style_ax(ax3, "Mutual Fund Folio Count Expansion by Asset Class (Crore, 2022–2025)")
    ax3.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
    ax3.legend(loc="upper left", ncol=5, frameon=True, facecolor="white", fontsize=8.2)

    p1 = EXPORT_DIR / "page1_industry_overview.png"
    fig.savefig(p1, dpi=140, facecolor=BG)
    plt.close(fig)
    page_paths.append(p1)

    # ---------- PAGE 2: Fund Performance ----------
    fig = plt.figure(figsize=(16, 9), facecolor=BG)
    _add_page_header(fig, "Fund Performance Analytics", "Risk-return positioning, composite scorecard rankings & benchmark tracking (2022–2026)", 2)
    top1 = sc.iloc[0]
    _add_kpi_card(fig, 0.025, 0.77, 0.225, 0.115, "#1 Ranked Scheme", f"{top1['composite_score']:.1f} / 100", top1["scheme_name"].split(" - ")[0][:28], NAVY)
    _add_kpi_card(fig, 0.267, 0.77, 0.225, 0.115, "Avg 3Y CAGR (Equity)", f"{sc[sc['category']=='Equity']['cagr_3yr_pct'].mean():.1f}%", f"Debt avg: {sc[sc['category']=='Debt']['cagr_3yr_pct'].mean():.1f}%", TEAL)
    _add_kpi_card(fig, 0.509, 0.77, 0.225, 0.115, "Avg Expense Ratio", f"{sc['expense_ratio_pct'].mean():.2f}%", f"Direct saves {sc[sc['plan']=='Regular']['expense_ratio_pct'].mean() - sc[sc['plan']=='Direct']['expense_ratio_pct'].mean():.2f}% pts", BLUE)
    _add_kpi_card(fig, 0.751, 0.77, 0.224, 0.115, "Worst Max Drawdown", f"{sc['max_drawdown_pct'].min():.1f}%", "Small Cap downside tail risk", CORAL)

    gs = gridspec.GridSpec(2, 2, left=0.055, right=0.965, top=0.72, bottom=0.075, wspace=0.22, hspace=0.35)
    ax1 = fig.add_subplot(gs[0, 0])
    for cat, col in [("Equity", NAVY), ("Debt", TEAL)]:
        sub = sc[sc["category"] == cat]
        ax1.scatter(sub["cagr_3yr_pct"], sub["annualised_volatility_pct"], s=sub["aum_crore"] / 140, color=col, alpha=0.8, edgecolor="white", label=cat)
    _style_ax(ax1, "3Y CAGR (%) vs Annualised Volatility (%)  [Bubble = AUM]")
    ax1.set_xlabel("3Y CAGR (%)", fontsize=8.5)
    ax1.set_ylabel("Volatility (%)", fontsize=8.5)
    ax1.legend(loc="upper left", frameon=True, facecolor="white", fontsize=8)

    ax2 = fig.add_subplot(gs[0, 1])
    top5_c = sc.head(5)["amfi_code"].tolist()
    cutoff = sorted(fact_nav["date"].unique())[-757]
    pal = [NAVY, TEAL, AMBER, INDIGO, BLUE]
    for i, c in enumerate(top5_c):
        s = fact_nav[(fact_nav["amfi_code"] == c) & (fact_nav["date"] >= cutoff)].set_index("date")["nav"]
        nm = sc.loc[sc["amfi_code"] == c, "scheme_name"].iloc[0].split(" - ")[0].replace("Fund", "").strip()
        ax2.plot(s.index, s / s.iloc[0] * 100, color=pal[i], lw=1.6, label=nm)
    b100 = fact_bench[(fact_bench["index_name"] == "NIFTY100") & (fact_bench["date"] >= cutoff)].set_index("date")["close_value"]
    ax2.plot(b100.index, b100 / b100.iloc[0] * 100, color=CORAL, ls="--", lw=2.0, label="NIFTY 100")
    _style_ax(ax2, "Top 5 Scorecard Funds vs NIFTY 100 (3Y Indexed=100)")
    ax2.xaxis.set_major_formatter(mdates.DateFormatter("%b '%y"))
    ax2.legend(loc="upper left", fontsize=7.0, ncol=2, frameon=True, facecolor="white")

    ax3 = fig.add_subplot(gs[1, :])
    ax3.axis("off")
    top10_tbl = sc[["overall_rank", "scheme_name", "sub_category", "plan", "cagr_3yr_pct", "sharpe_ratio", "alpha_ann_pct", "max_drawdown_pct", "expense_ratio_pct", "composite_score"]].head(10).copy()
    top10_tbl["scheme_name"] = top10_tbl["scheme_name"].str.split(" - ").str[0]
    col_lbls = ["Rank", "Scheme", "Category", "Plan", "3Y CAGR %", "Sharpe", "Alpha %", "Max DD %", "Exp %", "Score"]
    tbl = ax3.table(cellText=top10_tbl.values, colLabels=col_lbls, loc="center", cellLoc="center",
                    bbox=[0.0, 0.0, 1.0, 0.89],
                    colWidths=[0.05, 0.27, 0.12, 0.08, 0.09, 0.08, 0.08, 0.09, 0.07, 0.07])
    tbl.auto_set_font_size(False)
    tbl.set_fontsize(8.0)
    for (r, c), cell in tbl.get_celld().items():
        if r == 0:
            cell.set_facecolor(NAVY)
            cell.set_text_props(color="white", fontweight="bold")
        elif r % 2 == 0:
            cell.set_facecolor("#F8FAFC")
        cell.set_edgecolor("#E2E8F0")
    ax3.set_title("Top 10 Mutual Funds — Weighted Composite Scorecard (0–100)", fontsize=10.5, fontweight="bold", color=NAVY, loc="left", pad=6)

    p2 = EXPORT_DIR / "page2_fund_performance.png"
    fig.savefig(p2, dpi=140, facecolor=BG)
    plt.close(fig)
    page_paths.append(p2)

    # ---------- PAGE 3: Investor Analytics ----------
    fig = plt.figure(figsize=(16, 9), facecolor=BG)
    _add_page_header(fig, "Investor Analytics", "Geographic reach, T30 vs B30 tiers, demographic behavior & transaction mix (Jan 2024 – May 2025)", 3)
    tot_tx_cr = fact_tx["amount_inr"].sum() / 1e7
    avg_sip = fact_tx[fact_tx["transaction_type"] == "SIP"]["amount_inr"].mean()
    t30_pct = fact_tx[fact_tx["city_tier"] == "T30"]["amount_inr"].sum() / fact_tx["amount_inr"].sum() * 100
    kyc_pct = (fact_tx["kyc_status"] == "Verified").mean() * 100
    _add_kpi_card(fig, 0.025, 0.77, 0.225, 0.115, "Total Tx Value", f"₹{tot_tx_cr:,.1f} Cr", f"{len(fact_tx):,} txns | 5,000 investors", NAVY)
    _add_kpi_card(fig, 0.267, 0.77, 0.225, 0.115, "Avg SIP Ticket", f"₹{avg_sip:,.0f}", "Monthly recurring ticket", TEAL)
    _add_kpi_card(fig, 0.509, 0.77, 0.225, 0.115, "T30 Value Share", f"{t30_pct:.1f}%", f"B30 share: {100-t30_pct:.1f}%", BLUE)
    _add_kpi_card(fig, 0.751, 0.77, 0.224, 0.115, "KYC Verified", f"{kyc_pct:.1f}%", "Verified transaction share", AMBER)

    gs = gridspec.GridSpec(2, 2, left=0.075, right=0.965, top=0.72, bottom=0.075, wspace=0.24, hspace=0.36)
    ax1 = fig.add_subplot(gs[0, 0])
    st = fact_tx.groupby("state")["amount_inr"].sum().div(1e7).sort_values(ascending=True)
    ax1.barh(st.index, st.values, color=[NAVY if v == st.max() else BLUE for v in st.values], height=0.68)
    _style_ax(ax1, "Total Transaction Value by State (₹ Crore)")

    ax2 = fig.add_subplot(gs[0, 1])
    tt = fact_tx.groupby("transaction_type")["amount_inr"].sum().div(1e7).reindex(["Lumpsum", "Redemption", "SIP"])
    wedges, texts, autotexts = ax2.pie(tt.values, labels=tt.index, autopct="%1.1f%%", colors=[NAVY, CORAL, TEAL],
                                       wedgeprops=dict(width=0.45, edgecolor="white", lw=2), startangle=120, pctdistance=0.75)
    for at in autotexts:
        at.set_color("white")
        at.set_fontweight("bold")
        at.set_fontsize(8.5)
    ax2.set_title("Transaction Value Split (SIP / Lumpsum / Redemption)", fontsize=10.5, fontweight="bold", color=NAVY, pad=6)

    ax3 = fig.add_subplot(gs[1, 0])
    age_ord = ["18-25", "26-35", "36-45", "46-55", "56+"]
    age_sip = fact_tx[fact_tx["transaction_type"] == "SIP"].groupby("age_group")["amount_inr"].mean().reindex(age_ord)
    bars = ax3.bar(age_sip.index, age_sip.values, color=[BLUE, NAVY, BLUE, TEAL, AMBER], width=0.58)
    for b, v in zip(bars, age_sip.values):
        ax3.text(b.get_x() + b.get_width()/2, v + 180, f"₹{v:,.0f}", ha="center", fontsize=8, fontweight="bold")
    ax3.set_ylim(0, age_sip.max() * 1.18)
    _style_ax(ax3, "Average SIP Amount by Age Group (₹)")

    ax4 = fig.add_subplot(gs[1, 1])
    tx_m = fact_tx.set_index("transaction_date").resample("ME")["tx_id"].count()
    ax4.plot(tx_m.index, tx_m.values, color=NAVY, lw=2.3, marker="o", ms=4)
    ax4.fill_between(tx_m.index, tx_m.values, color="#DBEAFE", alpha=0.55)
    _style_ax(ax4, "Monthly Transaction Volume")
    ax4.xaxis.set_major_formatter(mdates.DateFormatter("%b '%y"))

    p3 = EXPORT_DIR / "page3_investor_analytics.png"
    fig.savefig(p3, dpi=140, facecolor=BG)
    plt.close(fig)
    page_paths.append(p3)

    # ---------- PAGE 4: SIP & Market Trends ----------
    fig = plt.figure(figsize=(16, 9), facecolor=BG)
    _add_page_header(fig, "SIP & Market Trends", "Monthly SIP inflows vs NIFTY 50, FY 2024–25 category inflow heatmap & top categories", 4)
    dec25_acct = fact_sip.iloc[-1]["active_sip_accounts_crore"]
    dec24_acct = fact_sip[fact_sip["month"] == "2024-12"]["active_sip_accounts_crore"].iloc[0]
    acct_yoy = (dec25_acct / dec24_acct - 1) * 100
    _add_kpi_card(fig, 0.025, 0.77, 0.225, 0.115, "SIP Inflow (Dec 2025)", f"₹{latest_sip['sip_inflow_crore']:,.0f} Cr", "+169.2% vs Jan 2022", NAVY)
    _add_kpi_card(fig, 0.267, 0.77, 0.225, 0.115, "Active SIP Accounts", f"{dec25_acct:.2f} Cr", f"+{acct_yoy:.1f}% YoY vs Dec 2024", TEAL)
    _add_kpi_card(fig, 0.509, 0.77, 0.225, 0.115, "Peak SIP AUM", f"₹{fact_sip['sip_aum_lakh_crore'].max():.1f}L Cr", "Industry SIP wealth base", BLUE)
    _add_kpi_card(fig, 0.751, 0.77, 0.224, 0.115, "Top Equity Cat (FY25)", "Sectoral", "₹103,829 Cr net inflow", AMBER)

    gs = gridspec.GridSpec(2, 2, left=0.07, right=0.965, top=0.72, bottom=0.075, wspace=0.28, hspace=0.38)
    ax1 = fig.add_subplot(gs[0, :])
    ax1.bar(fact_sip["month_dt"], fact_sip["sip_inflow_crore"], width=22, color="#93C5FD", edgecolor=BLUE, lw=0.4, label="SIP Inflow (₹ Cr)")
    ax1_r = ax1.twinx()
    n50_m = fact_bench[fact_bench["index_name"] == "NIFTY50"].set_index("date")["close_value"].resample("ME").mean()
    n50_m = n50_m.loc["2022-01":"2025-12"]
    ax1_r.plot(n50_m.index, n50_m.values, color=CORAL, lw=2.3, label="NIFTY 50 (Monthly Avg)")
    ax1_r.spines["top"].set_visible(False)
    ax1_r.tick_params(labelsize=8, labelcolor=CORAL)
    ax1_r.set_ylabel("NIFTY 50", color=CORAL, fontsize=8.5)
    _style_ax(ax1, "Dual-Axis: Monthly SIP Inflow (₹ Cr) vs NIFTY 50 (2022–2025)")
    ax1.xaxis.set_major_formatter(mdates.DateFormatter("%b '%y"))
    l1, lb1 = ax1.get_legend_handles_labels()
    l2, lb2 = ax1_r.get_legend_handles_labels()
    ax1.legend(l1 + l2, lb1 + lb2, loc="upper left", frameon=True, facecolor="white", fontsize=8.2)

    ax2 = fig.add_subplot(gs[1, 0])
    piv = fact_cat_in.pivot(index="category", columns="month", values="net_inflow_crore")
    piv = piv.loc[piv.sum(axis=1).sort_values(ascending=False).index]
    sns.heatmap(piv, cmap="YlGnBu", cbar=True, ax=ax2, xticklabels=2, yticklabels=True)
    ax2.set_title("FY 2024–25 Category Inflow Heatmap (₹ Cr)", fontsize=10.5, fontweight="bold", color=NAVY, loc="left", pad=8)
    ax2.tick_params(labelsize=7.2)
    ax2.set_xlabel("")
    ax2.set_ylabel("")

    ax3 = fig.add_subplot(gs[1, 1])
    top5_cat = fact_cat_in.groupby("category")["net_inflow_crore"].sum().nlargest(5).sort_values(ascending=True)
    bars = ax3.barh(top5_cat.index, top5_cat.values / 1000.0, color=[TEAL, BLUE, BLUE, BLUE, NAVY], height=0.62)
    for b, v in zip(bars, top5_cat.values / 1000.0):
        ax3.text(v + 8, b.get_y() + b.get_height()/2, f"₹{v:,.1f}K Cr", va="center", fontsize=8.2, fontweight="bold")
    ax3.set_xlim(0, top5_cat.max() / 1000.0 * 1.24)
    _style_ax(ax3, "Top 5 Categories by Net Inflow — FY 2024–25 (₹ '000 Cr)")

    p4 = EXPORT_DIR / "page4_sip_market_trends.png"
    fig.savefig(p4, dpi=140, facecolor=BG)
    plt.close(fig)
    page_paths.append(p4)

    # Assemble 4-page landscape PDF via Pillow
    imgs = [Image.open(p).convert("RGB") for p in page_paths]
    imgs[0].save(PDF_PATH, save_all=True, append_images=imgs[1:], resolution=140.0)
    print(f"Exported 4 dashboard PNGs -> {EXPORT_DIR}")
    print(f"Exported 4-page PDF       -> {PDF_PATH} ({PDF_PATH.stat().st_size/1024:.0f} KB)")
    return page_paths


def build_interactive_html(d: dict[str, pd.DataFrame]) -> None:
    """Build a standalone, offline-ready 4-page interactive Plotly.js HTML dashboard."""
    fact_aum = d["fact_aum"]
    fact_sip = d["fact_sip"]
    fact_folio = d["fact_folio"]
    fact_tx = d["fact_tx"].copy()
    fact_tx["month"] = fact_tx["transaction_date"].str.slice(0, 7)
    fact_cat_in = d["fact_cat_in"]
    fact_bench = d["fact_bench"]
    fact_nav = d["fact_nav"]
    sc = d["scorecard"]

    # Prepare compact weekly NAV series (every 5th trading day) so HTML stays fast & snappy
    nav_dates = sorted(fact_nav["date"].unique())
    keep_dates = set(nav_dates[::5] + [nav_dates[-1]])
    nav_sub = fact_nav[fact_nav["date"].isin(keep_dates)].copy()
    nav_dict = {
        code: {
            "d": g["date"].tolist(),
            "v": [round(float(x / g["nav"].iloc[0] * 100.0), 2) for x in g["nav"]],
        }
        for code, g in nav_sub.groupby("amfi_code")
    }
    bench_sub = fact_bench[fact_bench["date"].isin(keep_dates) & fact_bench["index_name"].isin(["NIFTY50", "NIFTY100"])]
    bench_dict = {
        idx: {
            "d": g["date"].tolist(),
            "v": [round(float(x / g["close_value"].iloc[0] * 100.0), 2) for x in g["close_value"]],
        }
        for idx, g in bench_sub.groupby("index_name")
    }

    # Aggregate transactions by (state, age_group, city_tier, transaction_type, month) for instant JS slicing!
    tx_agg = (
        fact_tx.groupby(["state", "age_group", "city_tier", "transaction_type", "month"], as_index=False)
        .agg(cnt=("tx_id", "count"), amt=("amount_inr", "sum"))
    )

    n50_monthly = (
        fact_bench[fact_bench["index_name"] == "NIFTY50"]
        .assign(month=lambda x: x["date"].str.slice(0, 7))
        .groupby("month", as_index=False)["close_value"].mean()
    )
    n50_monthly = n50_monthly[(n50_monthly["month"] >= "2022-01") & (n50_monthly["month"] <= "2025-12")]

    payload = {
        "aum": fact_aum.to_dict(orient="records"),
        "sip": fact_sip.to_dict(orient="records"),
        "folio": fact_folio.to_dict(orient="records"),
        "cat_in": fact_cat_in.to_dict(orient="records"),
        "n50_m": n50_monthly.to_dict(orient="records"),
        "scorecard": sc[[
            "overall_rank", "amfi_code", "scheme_name", "fund_house", "category",
            "sub_category", "plan", "cagr_3yr_pct", "annualised_volatility_pct",
            "sharpe_ratio", "alpha_ann_pct", "max_drawdown_pct", "expense_ratio_pct",
            "aum_crore", "composite_score"
        ]].to_dict(orient="records"),
        "nav": nav_dict,
        "bench": bench_dict,
        "tx": tx_agg.to_dict(orient="records"),
    }

    plotly_js = plotly.offline.get_plotlyjs()
    data_json = json.dumps(payload, separators=(",", ":"))

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>Bluestock MF Analytics — Interactive Dashboard</title>
<style>
  :root {{
    --navy:#0F2B5B; --blue:#1D5B9E; --teal:#0D9488; --amber:#D97706;
    --coral:#DC2626; --bg:#F1F5F9; --card:#FFFFFF; --border:#E2E8F0; --text:#0F172A; --muted:#64748B;
  }}
  * {{ box-sizing:border-box; margin:0; padding:0; font-family:"Segoe UI",system-ui,sans-serif; }}
  body {{ background:var(--bg); color:var(--text); }}
  header {{ background:linear-gradient(90deg,var(--navy),#173E7E); color:#fff; padding:16px 28px; display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:12px; }}
  header h1 {{ font-size:20px; font-weight:700; letter-spacing:0.2px; }}
  header p {{ font-size:12px; color:#CBD5E1; margin-top:2px; }}
  .tabs {{ display:flex; gap:8px; flex-wrap:wrap; }}
  .tab {{ background:rgba(255,255,255,0.12); color:#E2E8F0; border:1px solid rgba(255,255,255,0.2); padding:8px 16px; border-radius:8px; cursor:pointer; font-size:13px; font-weight:600; transition:all .15s; }}
  .tab:hover {{ background:rgba(255,255,255,0.22); }}
  .tab.active {{ background:#fff; color:var(--navy); }}
  main {{ max-width:1420px; margin:20px auto; padding:0 20px 36px; }}
  .page {{ display:none; }} .page.active {{ display:block; }}
  .filters {{ display:flex; gap:12px; flex-wrap:wrap; background:var(--card); border:1px solid var(--border); border-radius:10px; padding:12px 16px; margin-bottom:16px; align-items:center; }}
  .filters label {{ font-size:11px; font-weight:700; text-transform:uppercase; color:var(--muted); margin-right:6px; }}
  .filters select {{ padding:6px 10px; border:1px solid #CBD5E1; border-radius:6px; font-size:12.5px; color:var(--text); background:#fff; }}
  .kpis {{ display:grid; grid-template-columns:repeat(4,1fr); gap:14px; margin-bottom:16px; }}
  .kpi {{ background:var(--card); border:1px solid var(--border); border-top:4px solid var(--blue); border-radius:10px; padding:14px 16px; box-shadow:0 1px 3px rgba(15,23,42,0.05); }}
  .kpi.teal {{ border-top-color:var(--teal); }} .kpi.navy {{ border-top-color:var(--navy); }} .kpi.amber {{ border-top-color:var(--amber); }} .kpi.coral {{ border-top-color:var(--coral); }}
  .kpi .lbl {{ font-size:11px; font-weight:700; color:var(--muted); text-transform:uppercase; letter-spacing:0.4px; }}
  .kpi .val {{ font-size:26px; font-weight:800; color:var(--navy); margin:6px 0 3px; }}
  .kpi .sub {{ font-size:11.5px; color:var(--teal); font-weight:600; }}
  .grid2 {{ display:grid; grid-template-columns:1fr 1fr; gap:16px; margin-bottom:16px; }}
  .card {{ background:var(--card); border:1px solid var(--border); border-radius:10px; padding:14px; box-shadow:0 1px 3px rgba(15,23,42,0.05); }}
  .card h3 {{ font-size:13.5px; color:var(--navy); margin-bottom:8px; }}
  .plot {{ width:100%; height:330px; }}
  .plot.tall {{ height:380px; }}
  table {{ width:100%; border-collapse:collapse; font-size:12px; }}
  th {{ background:var(--navy); color:#fff; padding:8px; text-align:left; cursor:pointer; user-select:none; position:sticky; top:0; }}
  td {{ padding:7px 8px; border-bottom:1px solid var(--border); }}
  tr:nth-child(even) {{ background:#F8FAFC; }}
  .tbl-wrap {{ max-height:360px; overflow:auto; border-radius:8px; border:1px solid var(--border); }}
  footer {{ text-align:center; font-size:11.5px; color:var(--muted); margin-top:20px; }}
  @media(max-width:960px) {{ .kpis {{ grid-template-columns:1fr 1fr; }} .grid2 {{ grid-template-columns:1fr; }} }}
</style>
<script>{plotly_js}</script>
</head>
<body>
<header>
  <div>
    <h1>BLUESTOCK FINTECH — Mutual Fund Analytics Platform</h1>
    <p>Interactive 4-Page Executive Dashboard | AMFI India, mfapi.in &amp; NSE/BSE Public Data (2022–2026)</p>
  </div>
  <div class="tabs">
    <button class="tab active" onclick="showPage('p1',this)">1. Industry Overview</button>
    <button class="tab" onclick="showPage('p2',this)">2. Fund Performance</button>
    <button class="tab" onclick="showPage('p3',this)">3. Investor Analytics</button>
    <button class="tab" onclick="showPage('p4',this)">4. SIP &amp; Market Trends</button>
  </div>
</header>
<main>
  <!-- PAGE 1 -->
  <section id="p1" class="page active">
    <div class="kpis">
      <div class="kpi navy"><div class="lbl">Industry AUM (Dec 2025)</div><div class="val">₹81.0L Cr</div><div class="sub">Top-10 AMCs: ₹62.74L Cr</div></div>
      <div class="kpi teal"><div class="lbl">Monthly SIP Inflow</div><div class="val">₹31,002 Cr</div><div class="sub">+169.2% vs Jan 2022</div></div>
      <div class="kpi"><div class="lbl">Total Industry Folios</div><div class="val">26.12 Cr</div><div class="sub">+97.0% vs Jan 2022</div></div>
      <div class="kpi amber"><div class="lbl">Industry Schemes</div><div class="val">1,908</div><div class="sub">40 tracked across 10 AMCs</div></div>
    </div>
    <div class="grid2">
      <div class="card"><h3>Top-10 AMC Combined AUM Trajectory (₹ Lakh Cr)</h3><div id="p1_aum_line" class="plot"></div></div>
      <div class="card"><h3>AUM by Fund House — Dec 2025 (₹ Lakh Cr)</h3><div id="p1_amc_bar" class="plot"></div></div>
    </div>
    <div class="card"><h3>Mutual Fund Folio Count Expansion by Asset Class (Crore)</h3><div id="p1_folio_area" class="plot"></div></div>
  </section>

  <!-- PAGE 2 -->
  <section id="p2" class="page">
    <div class="filters">
      <div><label>Fund House</label><select id="f_amc" onchange="renderP2()"><option value="ALL">All AMCs</option></select></div>
      <div><label>Category</label><select id="f_cat" onchange="renderP2()"><option value="ALL">All Categories</option></select></div>
      <div><label>Plan</label><select id="f_plan" onchange="renderP2()"><option value="ALL">All Plans</option><option value="Direct">Direct</option><option value="Regular">Regular</option></select></div>
      <div><label>Compare Fund vs Benchmark</label><select id="f_fund" onchange="renderP2Nav()"></select></div>
    </div>
    <div class="grid2">
      <div class="card"><h3>Return (3Y CAGR %) vs Volatility (%) — Bubble = AUM</h3><div id="p2_scatter" class="plot"></div></div>
      <div class="card"><h3>Selected Fund vs NIFTY 50 &amp; NIFTY 100 (Indexed = 100)</h3><div id="p2_nav" class="plot"></div></div>
    </div>
    <div class="card">
      <h3>Sortable Composite Fund Scorecard (Click Any Header to Sort)</h3>
      <div class="tbl-wrap"><table id="p2_table"><thead><tr>
        <th onclick="sortTbl('overall_rank')">Rank</th><th onclick="sortTbl('scheme_name')">Scheme</th>
        <th onclick="sortTbl('fund_house')">AMC</th><th onclick="sortTbl('sub_category')">Category</th>
        <th onclick="sortTbl('plan')">Plan</th><th onclick="sortTbl('cagr_3yr_pct')">3Y CAGR %</th>
        <th onclick="sortTbl('sharpe_ratio')">Sharpe</th><th onclick="sortTbl('alpha_ann_pct')">Alpha %</th>
        <th onclick="sortTbl('max_drawdown_pct')">Max DD %</th><th onclick="sortTbl('expense_ratio_pct')">Exp %</th>
        <th onclick="sortTbl('composite_score')">Score</th>
      </tr></thead><tbody></tbody></table></div>
    </div>
  </section>

  <!-- PAGE 3 -->
  <section id="p3" class="page">
    <div class="filters">
      <div><label>State</label><select id="f_state" onchange="renderP3()"><option value="ALL">All States</option></select></div>
      <div><label>Age Group</label><select id="f_age" onchange="renderP3()"><option value="ALL">All Ages</option></select></div>
      <div><label>City Tier</label><select id="f_tier" onchange="renderP3()"><option value="ALL">All Tiers</option><option value="T30">T30</option><option value="B30">B30</option></select></div>
    </div>
    <div class="kpis">
      <div class="kpi navy"><div class="lbl">Filtered Tx Value</div><div class="val" id="k3_val">-</div><div class="sub" id="k3_cnt">-</div></div>
      <div class="kpi teal"><div class="lbl">Avg SIP Ticket</div><div class="val" id="k3_sip">-</div><div class="sub">Filtered SIP average</div></div>
      <div class="kpi"><div class="lbl">T30 Value Share</div><div class="val" id="k3_t30">-</div><div class="sub">Top 30 vs Beyond 30</div></div>
      <div class="kpi coral"><div class="lbl">Net Flow (In − Out)</div><div class="val" id="k3_net">-</div><div class="sub">SIP + Lumpsum − Redemption</div></div>
    </div>
    <div class="grid2">
      <div class="card"><h3>Transaction Value by State (₹ Crore)</h3><div id="p3_state" class="plot"></div></div>
      <div class="card"><h3>SIP vs Lumpsum vs Redemption Value Split</h3><div id="p3_donut" class="plot"></div></div>
      <div class="card"><h3>Average SIP Amount by Age Group (₹)</h3><div id="p3_age" class="plot"></div></div>
      <div class="card"><h3>Monthly Transaction Volume</h3><div id="p3_monthly" class="plot"></div></div>
    </div>
  </section>

  <!-- PAGE 4 -->
  <section id="p4" class="page">
    <div class="kpis">
      <div class="kpi navy"><div class="lbl">SIP Inflow (Dec 2025)</div><div class="val">₹31,002 Cr</div><div class="sub">All-time peak</div></div>
      <div class="kpi teal"><div class="lbl">Active SIP Accounts</div><div class="val">9.35 Cr</div><div class="sub">+10.0% YoY vs Dec 2024</div></div>
      <div class="kpi"><div class="lbl">Peak SIP AUM</div><div class="val">₹15.9L Cr</div><div class="sub">Dec 2025 industry wealth</div></div>
      <div class="kpi amber"><div class="lbl">Top Equity Cat (FY25)</div><div class="val">Sectoral</div><div class="sub">₹103,829 Cr net inflow</div></div>
    </div>
    <div class="card" style="margin-bottom:16px"><h3>Dual-Axis: Monthly SIP Inflows (₹ Cr) vs NIFTY 50 (2022–2025)</h3><div id="p4_dual" class="plot"></div></div>
    <div class="grid2">
      <div class="card"><h3>FY 2024–25 Category Net Inflows Heatmap (₹ Cr)</h3><div id="p4_heat" class="plot tall"></div></div>
      <div class="card"><h3>Top 5 Categories by Net Inflow — FY 2024–25 (₹ Cr)</h3><div id="p4_top5" class="plot tall"></div></div>
    </div>
  </section>
  <footer>Bluestock Fintech Mutual Fund Analytics Capstone — Standalone Offline Interactive Dashboard</footer>
</main>
<script>
const D = {data_json};
const cfg = {{responsive:true, displayModeBar:false}};
let sortCol = 'composite_score', sortAsc = false;

function showPage(id, btn) {{
  document.querySelectorAll('.page').forEach(p=>p.classList.remove('active'));
  document.querySelectorAll('.tab').forEach(t=>t.classList.remove('active'));
  document.getElementById(id).classList.add('active');
  btn.classList.add('active');
  setTimeout(()=>window.dispatchEvent(new Event('resize')), 60);
}}

function renderP1() {{
  const byDate = {{}};
  D.aum.forEach(r => byDate[r.date] = (byDate[r.date]||0) + r.aum_lakh_crore);
  const dates = Object.keys(byDate).sort();
  Plotly.newPlot('p1_aum_line', [{{x:dates, y:dates.map(d=>byDate[d]), mode:'lines+markers', fill:'tozeroy', fillcolor:'rgba(29,91,158,0.14)', line:{{color:'#0F2B5B',width:2.5}}}}], {{margin:{{t:12,r:18,b:36,l:48}}, yaxis:{{title:'₹ Lakh Cr'}}}}, cfg);

  const maxDt = dates[dates.length-1];
  const lat = D.aum.filter(r=>r.date===maxDt).sort((a,b)=>a.aum_lakh_crore-b.aum_lakh_crore);
  Plotly.newPlot('p1_amc_bar', [{{type:'bar', orientation:'h', y:lat.map(r=>r.fund_house.replace(' Mutual Fund','').replace(' MF','')), x:lat.map(r=>r.aum_lakh_crore), marker:{{color:lat.map(r=>r.fund_house.includes('SBI')?'#0F2B5B':'#1D5B9E')}}, text:lat.map(r=>'₹'+r.aum_lakh_crore.toFixed(1)+'L'), textposition:'outside'}}], {{margin:{{t:12,r:48,b:36,l:120}}, xaxis:{{title:'₹ Lakh Cr', range:[0,15]}}}}, cfg);

  const fm = D.folio.map(r=>r.month);
  Plotly.newPlot('p1_folio_area', [
    {{x:fm, y:D.folio.map(r=>r.equity_folios_crore), name:'Equity', stackgroup:'one', fillcolor:'rgba(29,91,158,0.75)', line:{{color:'#1D5B9E'}}}},
    {{x:fm, y:D.folio.map(r=>r.debt_folios_crore), name:'Debt', stackgroup:'one', fillcolor:'rgba(13,148,136,0.75)', line:{{color:'#0D9488'}}}},
    {{x:fm, y:D.folio.map(r=>r.hybrid_folios_crore), name:'Hybrid', stackgroup:'one', fillcolor:'rgba(217,119,6,0.75)', line:{{color:'#D97706'}}}},
    {{x:fm, y:D.folio.map(r=>r.others_folios_crore), name:'Others', stackgroup:'one', fillcolor:'rgba(148,163,184,0.75)', line:{{color:'#94A3B8'}}}},
  ], {{margin:{{t:14,r:18,b:36,l:48}}, yaxis:{{title:'Folios (Crore)'}}, legend:{{orientation:'h', y:1.12}}}}, cfg);
}}

function initFilters() {{
  [...new Set(D.scorecard.map(r=>r.fund_house))].sort().forEach(v=>document.getElementById('f_amc').add(new Option(v,v)));
  [...new Set(D.scorecard.map(r=>r.sub_category))].sort().forEach(v=>document.getElementById('f_cat').add(new Option(v,v)));
  D.scorecard.forEach(r=>document.getElementById('f_fund').add(new Option('#'+r.overall_rank+' '+r.scheme_name.split(' - ')[0]+' ('+r.plan[0]+')', r.amfi_code)));
  [...new Set(D.tx.map(r=>r.state))].sort().forEach(v=>document.getElementById('f_state').add(new Option(v,v)));
  ['18-25','26-35','36-45','46-55','56+'].forEach(v=>document.getElementById('f_age').add(new Option(v,v)));
}}

function filteredSC() {{
  const amc = document.getElementById('f_amc').value, cat = document.getElementById('f_cat').value, plan = document.getElementById('f_plan').value;
  return D.scorecard.filter(r => (amc==='ALL'||r.fund_house===amc) && (cat==='ALL'||r.sub_category===cat) && (plan==='ALL'||r.plan===plan));
}}

function sortTbl(col) {{
  if (sortCol===col) sortAsc=!sortAsc; else {{ sortCol=col; sortAsc=(col==='overall_rank'||col==='scheme_name'||col==='fund_house'||col==='expense_ratio_pct'); }}
  renderP2Table();
}}

function renderP2Table() {{
  const rows = filteredSC().sort((a,b) => typeof a[sortCol]==='string' ? (sortAsc?a[sortCol].localeCompare(b[sortCol]):b[sortCol].localeCompare(a[sortCol])) : (sortAsc?a[sortCol]-b[sortCol]:b[sortCol]-a[sortCol]));
  const tb = document.querySelector('#p2_table tbody');
  tb.innerHTML = rows.map(r=>`<tr><td><b>#${{r.overall_rank}}</b></td><td>${{r.scheme_name.split(' - ')[0]}}</td><td>${{r.fund_house}}</td><td>${{r.sub_category}}</td><td>${{r.plan}}</td><td>${{r.cagr_3yr_pct.toFixed(2)}}%</td><td>${{r.sharpe_ratio.toFixed(3)}}</td><td>${{r.alpha_ann_pct.toFixed(2)}}%</td><td>${{r.max_drawdown_pct.toFixed(2)}}%</td><td>${{r.expense_ratio_pct.toFixed(2)}}%</td><td><b>${{r.composite_score.toFixed(1)}}</b></td></tr>`).join('');
}}

function renderP2() {{
  const rows = filteredSC();
  const eq = rows.filter(r=>r.category==='Equity'), dt = rows.filter(r=>r.category==='Debt');
  Plotly.newPlot('p2_scatter', [
    {{name:'Equity', mode:'markers', x:eq.map(r=>r.cagr_3yr_pct), y:eq.map(r=>r.annualised_volatility_pct), text:eq.map(r=>r.scheme_name), marker:{{size:eq.map(r=>Math.max(10,Math.sqrt(r.aum_crore)/6)), color:'#0F2B5B', opacity:0.82}}}},
    {{name:'Debt', mode:'markers', x:dt.map(r=>r.cagr_3yr_pct), y:dt.map(r=>r.annualised_volatility_pct), text:dt.map(r=>r.scheme_name), marker:{{size:dt.map(r=>Math.max(10,Math.sqrt(r.aum_crore)/6)), color:'#0D9488', opacity:0.82}}}},
  ], {{margin:{{t:14,r:16,b:40,l:48}}, xaxis:{{title:'3Y CAGR (%)'}}, yaxis:{{title:'Ann. Volatility (%)'}}, legend:{{orientation:'h',y:1.12}}}}, cfg);
  renderP2Table();
  renderP2Nav();
}}

function renderP2Nav() {{
  const code = document.getElementById('f_fund').value;
  const f = D.nav[code], meta = D.scorecard.find(r=>r.amfi_code===code);
  Plotly.newPlot('p2_nav', [
    {{name:meta.scheme_name.split(' - ')[0], x:f.d, y:f.v, mode:'lines', line:{{color:'#0F2B5B',width:2.3}}}},
    {{name:'NIFTY 100', x:D.bench.NIFTY100.d, y:D.bench.NIFTY100.v, mode:'lines', line:{{color:'#DC2626',width:1.8,dash:'dot'}}}},
    {{name:'NIFTY 50', x:D.bench.NIFTY50.d, y:D.bench.NIFTY50.v, mode:'lines', line:{{color:'#64748B',width:1.6,dash:'dash'}}}},
  ], {{margin:{{t:14,r:16,b:36,l:48}}, yaxis:{{title:'Indexed (Base=100)'}}, legend:{{orientation:'h',y:1.12}}}}, cfg);
}}

function renderP3() {{
  const s = document.getElementById('f_state').value, a = document.getElementById('f_age').value, t = document.getElementById('f_tier').value;
  const rows = D.tx.filter(r=>(s==='ALL'||r.state===s)&&(a==='ALL'||r.age_group===a)&&(t==='ALL'||r.city_tier===t));
  let totAmt=0, totCnt=0, sipAmt=0, sipCnt=0, t30=0, redAmt=0;
  const byState={{}}, byType={{SIP:0,Lumpsum:0,Redemption:0}}, byAge={{}}, byMo={{}};
  rows.forEach(r=>{{
    totAmt+=r.amt; totCnt+=r.cnt;
    if(r.transaction_type==='SIP'){{ sipAmt+=r.amt; sipCnt+=r.cnt; byAge[r.age_group]=(byAge[r.age_group]||[0,0]); byAge[r.age_group][0]+=r.amt; byAge[r.age_group][1]+=r.cnt; }}
    if(r.transaction_type==='Redemption') redAmt+=r.amt;
    if(r.city_tier==='T30') t30+=r.amt;
    byState[r.state]=(byState[r.state]||0)+r.amt/1e7;
    byType[r.transaction_type]+=r.amt/1e7;
    byMo[r.month]=(byMo[r.month]||0)+r.cnt;
  }});
  document.getElementById('k3_val').textContent='₹'+(totAmt/1e7).toFixed(1)+' Cr';
  document.getElementById('k3_cnt').textContent=totCnt.toLocaleString()+' transactions';
  document.getElementById('k3_sip').textContent=sipCnt?'₹'+Math.round(sipAmt/sipCnt).toLocaleString():'—';
  document.getElementById('k3_t30').textContent=totAmt?(t30/totAmt*100).toFixed(1)+'%':'—';
  document.getElementById('k3_net').textContent='₹'+((totAmt-2*redAmt)/1e7).toFixed(1)+' Cr';

  const stKeys=Object.keys(byState).sort((x,y)=>byState[x]-byState[y]);
  Plotly.newPlot('p3_state',[{{type:'bar',orientation:'h',y:stKeys,x:stKeys.map(k=>byState[k]),marker:{{color:'#1D5B9E'}}}}],{{margin:{{t:10,r:20,b:36,l:115}},xaxis:{{title:'₹ Crore'}}}},cfg);
  Plotly.newPlot('p3_donut',[{{type:'pie',hole:0.52,labels:Object.keys(byType),values:Object.values(byType),marker:{{colors:['#0D9488','#0F2B5B','#DC2626']}}}}],{{margin:{{t:10,r:10,b:10,l:10}}}},cfg);
  const ages=['18-25','26-35','36-45','46-55','56+'].filter(k=>byAge[k]);
  Plotly.newPlot('p3_age',[{{type:'bar',x:ages,y:ages.map(k=>Math.round(byAge[k][0]/byAge[k][1])),marker:{{color:'#0D9488'}}}}],{{margin:{{t:10,r:16,b:36,l:52}},yaxis:{{title:'Avg SIP (₹)'}}}},cfg);
  const mos=Object.keys(byMo).sort();
  Plotly.newPlot('p3_monthly',[{{x:mos,y:mos.map(m=>byMo[m]),mode:'lines+markers',fill:'tozeroy',fillcolor:'rgba(15,43,91,0.12)',line:{{color:'#0F2B5B',width:2.3}}}}],{{margin:{{t:10,r:16,b:36,l:48}},yaxis:{{title:'Transactions'}}}},cfg);
}}

function renderP4() {{
  Plotly.newPlot('p4_dual', [
    {{name:'SIP Inflow (₹ Cr)', type:'bar', x:D.sip.map(r=>r.month), y:D.sip.map(r=>r.sip_inflow_crore), marker:{{color:'#93C5FD'}}}},
    {{name:'NIFTY 50 Avg', type:'scatter', mode:'lines', x:D.n50_m.map(r=>r.month), y:D.n50_m.map(r=>r.close_value), yaxis:'y2', line:{{color:'#DC2626',width:2.4}}}},
  ], {{margin:{{t:14,r:56,b:38,l:56}}, yaxis:{{title:'SIP Inflow (₹ Cr)'}}, yaxis2:{{title:'NIFTY 50',overlaying:'y',side:'right'}}, legend:{{orientation:'h',y:1.12}}}}, cfg);

  const cats=[...new Set(D.cat_in.map(r=>r.category))];
  const mos=[...new Set(D.cat_in.map(r=>r.month))].sort();
  const catTot={{}}; D.cat_in.forEach(r=>catTot[r.category]=(catTot[r.category]||0)+r.net_inflow_crore);
  cats.sort((a,b)=>catTot[a]-catTot[b]);
  const map={{}}; D.cat_in.forEach(r=>map[r.category+'|'+r.month]=r.net_inflow_crore);
  Plotly.newPlot('p4_heat',[{{type:'heatmap',x:mos,y:cats,z:cats.map(c=>mos.map(m=>map[c+'|'+m]||0)),colorscale:'YlGnBu'}}],{{margin:{{t:12,r:16,b:56,l:120}}}},cfg);

  const top5=Object.entries(catTot).sort((a,b)=>b[1]-a[1]).slice(0,5).reverse();
  Plotly.newPlot('p4_top5',[{{type:'bar',orientation:'h',y:top5.map(e=>e[0]),x:top5.map(e=>e[1]),marker:{{color:['#0D9488','#1D5B9E','#1D5B9E','#1D5B9E','#0F2B5B']}},text:top5.map(e=>'₹'+(e[1]/1000).toFixed(1)+'K Cr'),textposition:'outside'}}],{{margin:{{t:12,r:72,b:36,l:125}},xaxis:{{title:'Net Inflow (₹ Cr)',range:[0,top5[top5.length-1][1]*1.25]}}}},cfg);
}}

initFilters(); renderP1(); renderP2(); renderP3(); renderP4();
</script>
</body>
</html>"""

    HTML_PATH.write_text(html, encoding="utf-8")
    size_mb = HTML_PATH.stat().st_size / (1024 * 1024)
    print(f"Exported standalone HTML  -> {HTML_PATH} ({size_mb:.2f} MB)")


def main() -> None:
    DASH_DIR.mkdir(parents=True, exist_ok=True)
    data = load_data()
    build_static_exports(data)
    build_interactive_html(data)


if __name__ == "__main__":
    main()
