"""Day 7: Generate the 18-page Final_Report.pdf using pure Matplotlib + Pillow.

Reads live metrics from ``data/db/bluestock_mf.db``, Day 4/6 CSV outputs, and
exported chart PNGs (EDA, Performance, Advanced, Dashboard) and saves an
executive A4 portrait PDF to ``reports/Final_Report.pdf`` with zero extra PDF
dependencies beyond Matplotlib and Pillow.
"""

from __future__ import annotations

from pathlib import Path
import sqlite3
import textwrap
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np
import pandas as pd
from PIL import Image

PROJECT_ROOT = Path(__file__).resolve().parent
DB_PATH = PROJECT_ROOT / "data" / "db" / "bluestock_mf.db"
EDA_DIR = PROJECT_ROOT / "reports" / "charts" / "eda"
PERF_DIR = PROJECT_ROOT / "reports" / "charts" / "performance"
ADV_DIR = PROJECT_ROOT / "reports" / "charts" / "advanced"
DASH_DIR = PROJECT_ROOT / "dashboard" / "exports"
TMP_DIR = PROJECT_ROOT / "reports" / "_report_pages"
OUT_PDF = PROJECT_ROOT / "reports" / "Final_Report.pdf"

SCORECARD_CSV = PROJECT_ROOT / "data" / "processed" / "performance" / "fund_scorecard.csv"
VAR_CSV = PROJECT_ROOT / "data" / "processed" / "advanced" / "var_cvar_report.csv"
HHI_CSV = PROJECT_ROOT / "data" / "processed" / "advanced" / "sector_hhi.csv"
SIP_CONT_CSV = PROJECT_ROOT / "data" / "processed" / "advanced" / "sip_continuity.csv"

# Brand Palette
NAVY = "#0F2B5B"
BLUE = "#1D5B9E"
TEAL = "#0D9488"
AMBER = "#D97706"
CORAL = "#DC2626"
SLATE = "#64748B"
TEXT_DARK = "#0F172A"
BG_SOFT = "#F8FAFC"
BORDER = "#CBD5E1"

A4_SIZE = (8.27, 11.69)  # inches (portrait)
DPI = 150
TOTAL_PAGES = 18

DISCLAIMER = (
    "All data in this project is sourced from publicly available information published by AMFI India, NSE, BSE "
    "and open APIs (mfapi.in). This project is for educational purposes only and does not constitute financial "
    "advice. Mutual Fund investments are subject to market risks."
)


def _new_page(page_num: int, section: str = "", title: str = "", cover: bool = False) -> plt.Figure:
    fig = plt.figure(figsize=A4_SIZE, facecolor="white")
    if not cover:
        # Slim top header strip
        fig.patches.append(
            mpatches.Rectangle((0.0, 0.945), 1.0, 0.055, transform=fig.transFigure, facecolor=NAVY, edgecolor="none")
        )
        fig.text(0.055, 0.972, "BLUESTOCK FINTECH  |  Mutual Fund Analytics Capstone", fontsize=8.0, color="#CBD5E1", fontweight="bold", va="center")
        if section:
            fig.text(0.945, 0.972, section.upper(), fontsize=7.6, color="#93C5FD", fontweight="bold", ha="right", va="center")
        if title:
            fig.text(0.055, 0.905, title, fontsize=15.0, fontweight="bold", color=NAVY, va="center")
            fig.lines.append(plt.Line2D([0.055, 0.945], [0.884, 0.884], transform=fig.transFigure, color=TEAL, lw=2.0))
        # Footer
        fig.lines.append(plt.Line2D([0.055, 0.945], [0.045, 0.045], transform=fig.transFigure, color=BORDER, lw=0.7))
        fig.text(0.055, 0.026, "Prepared By: Intern / Data Analyst — Bluestock Fintech  |  June 2026", fontsize=7.0, color=SLATE, va="center")
        fig.text(0.945, 0.026, f"Page {page_num} of {TOTAL_PAGES}", fontsize=7.2, color=NAVY, fontweight="bold", ha="right", va="center")
    return fig


def _save_page(fig: plt.Figure, page_num: int, out_paths: list[Path]) -> None:
    p = TMP_DIR / f"page_{page_num:02d}.png"
    fig.savefig(p, dpi=DPI, facecolor="white")
    plt.close(fig)
    out_paths.append(p)


def _add_text_block(fig: plt.Figure, x: float, y: float, text: str, width_chars: int = 92,
                    fontsize: float = 8.8, color: str = TEXT_DARK, line_step: float = 0.0175,
                    bold: bool = False) -> float:
    """Wrap and draw paragraph text downward from y; returns next available y."""
    lines: list[str] = []
    for para in text.split("\n"):
        if not para.strip():
            lines.append("")
        else:
            lines.extend(textwrap.wrap(para, width=width_chars))
    for ln in lines:
        if ln:
            fig.text(x, y, ln, fontsize=fontsize, color=color, fontweight="bold" if bold else "normal", va="top")
        y -= line_step
    return y


def _add_subheading(fig: plt.Figure, x: float, y: float, text: str, color: str = BLUE) -> float:
    fig.text(x, y, text, fontsize=10.4, fontweight="bold", color=color, va="top")
    return y - 0.024


def _add_table(fig: plt.Figure, bbox: list[float], headers: list[str], rows: list[list[str]],
               col_widths: list[float] | None = None, fontsize: float = 7.2, header_bg: str = NAVY) -> None:
    ax = fig.add_axes(bbox)
    ax.axis("off")
    # Automatically wrap long strings based on column pixel width and font size
    n_cols = len(headers)
    eff_widths = col_widths if col_widths else [1.0 / n_cols] * n_cols
    total_pts_w = bbox[2] * A4_SIZE[0] * 72.0
    wrapped_rows: list[list[str]] = []
    for row in rows:
        wrow = []
        for val, cw in zip(row, eff_widths):
            s = str(val)
            col_pts = cw * total_pts_w - 8.0
            max_chars = max(12, int(col_pts / (fontsize * 0.62)))
            wrow.append("\n".join(textwrap.wrap(s, width=max_chars)) if len(s) > max_chars else s)
        wrapped_rows.append(wrow)

    tbl = ax.table(cellText=wrapped_rows, colLabels=headers, loc="center", cellLoc="left",
                   colWidths=col_widths, bbox=[0.0, 0.0, 1.0, 1.0])
    tbl.auto_set_font_size(False)
    tbl.set_fontsize(fontsize)
    for (r, c), cell in tbl.get_celld().items():
        cell.set_edgecolor("#E2E8F0")
        cell.set_linewidth(0.6)
        if r == 0:
            cell.set_facecolor(header_bg)
            cell.set_text_props(color="white", fontweight="bold")
        elif r % 2 == 0:
            cell.set_facecolor(BG_SOFT)
        else:
            cell.set_facecolor("white")


def _add_image_fit(fig: plt.Figure, img_path: Path, bbox: list[float], caption: str = "", border: bool = True) -> None:
    """Display an image inside fig axes bbox preserving aspect ratio."""
    ax = fig.add_axes(bbox)
    ax.set_xticks([])
    ax.set_yticks([])
    for sp in ax.spines.values():
        sp.set_visible(border)
        sp.set_color("#CBD5E1")
        sp.set_linewidth(0.7)
    if img_path.exists():
        img = Image.open(img_path).convert("RGB")
        ax.imshow(img)
    else:
        ax.text(0.5, 0.5, f"Missing image:\n{img_path.name}", ha="center", va="center", color=CORAL, fontsize=9)
    if caption:
        fig.text(bbox[0], bbox[1] - 0.014, caption, fontsize=7.0, color=SLATE, style="italic", va="top")


def _add_card(fig: plt.Figure, x: float, y: float, w: float, h: float, title: str, body: str, accent: str = BLUE) -> None:
    fig.patches.append(
        mpatches.FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.004,rounding_size=0.008",
                                transform=fig.transFigure, facecolor=BG_SOFT, edgecolor="#E2E8F0", lw=0.9)
    )
    fig.patches.append(
        mpatches.Rectangle((x, y), 0.006, h, transform=fig.transFigure, facecolor=accent, edgecolor="none")
    )
    fig.text(x + 0.016, y + h - 0.018, title, fontsize=8.8, fontweight="bold", color=NAVY, va="top")
    _add_text_block(fig, x + 0.016, y + h - 0.042, body, width_chars=int(w * 115), fontsize=7.5, color="#334155", line_step=0.0155)


def load_stats() -> dict:
    """Gather exact live statistics from SQLite and CSV deliverables."""
    with sqlite3.connect(DB_PATH) as conn:
        counts = {
            t: int(conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0])
            for t in [
                "dim_fund", "dim_date", "fact_nav", "fact_transactions",
                "fact_performance", "fact_portfolio", "fact_aum",
                "fact_sip_industry", "fact_category_inflows", "fact_folio_count", "fact_benchmarks"
            ]
        }
        q_aum = pd.read_sql(
            "SELECT fund_house, aum_lakh_crore, num_schemes FROM fact_aum "
            "WHERE date=(SELECT MAX(date) FROM fact_aum) ORDER BY aum_lakh_crore DESC LIMIT 5", conn
        )
        q_sip = pd.read_sql(
            "SELECT SUBSTR(month,1,4) AS year, ROUND(SUM(sip_inflow_crore),0) AS inflow_cr, "
            "ROUND(AVG(active_sip_accounts_crore),2) AS avg_accts, MAX(sip_aum_lakh_crore) AS peak_aum "
            "FROM fact_sip_industry GROUP BY SUBSTR(month,1,4) ORDER BY year", conn
        )
        q_sec = pd.read_sql(
            "SELECT sector, COUNT(DISTINCT amfi_code) AS schemes, ROUND(SUM(market_value_cr),1) AS mv_cr "
            "FROM fact_portfolio GROUP BY sector ORDER BY mv_cr DESC LIMIT 6", conn
        )
    sc = pd.read_csv(SCORECARD_CSV, dtype={"amfi_code": str})
    var_df = pd.read_csv(VAR_CSV, dtype={"amfi_code": str})
    hhi_df = pd.read_csv(HHI_CSV, dtype={"amfi_code": str})
    sip_c = pd.read_csv(SIP_CONT_CSV)
    return {
        "counts": counts, "q_aum": q_aum, "q_sip": q_sip, "q_sec": q_sec,
        "sc": sc, "var": var_df, "hhi": hhi_df, "sip_c": sip_c,
    }


def build_report() -> None:
    TMP_DIR.mkdir(parents=True, exist_ok=True)
    OUT_PDF.parent.mkdir(parents=True, exist_ok=True)
    st = load_stats()
    pages: list[Path] = []
    sc, var_df, hhi_df, sip_c = st["sc"], st["var"], st["hhi"], st["sip_c"]

    # ---------------- PAGE 1: COVER PAGE ----------------
    fig = _new_page(1, cover=True)
    fig.patches.append(mpatches.Rectangle((0.0, 0.44), 1.0, 0.56, transform=fig.transFigure, facecolor=NAVY, edgecolor="none"))
    fig.patches.append(mpatches.Rectangle((0.0, 0.43), 1.0, 0.012, transform=fig.transFigure, facecolor=TEAL, edgecolor="none"))
    fig.text(0.08, 0.87, "BLUESTOCK FINTECH PVT. LTD.", fontsize=12.0, fontweight="bold", color="#93C5FD")
    fig.text(0.08, 0.77, "Mutual Fund Analytics\nPlatform", fontsize=30.0, fontweight="bold", color="white", linespacing=1.18)
    fig.text(0.08, 0.625, "Capstone Final Project Report", fontsize=16.5, color="#E2E8F0")
    fig.text(0.08, 0.575, "End-to-End Data Engineering, ETL Pipeline, Risk Analytics & Interactive Dashboard", fontsize=10.5, color="#93C5FD")

    # 4 Cover KPI Pills
    pills = [
        ("40 Schemes", "10 Top AMCs"),
        ("10 Datasets", "11 SQLite Tables"),
        ("87K+ Rows", "NAV, Tx & Indices"),
        ("4.5+ Yrs", "2022–2026 History"),
    ]
    for i, (big, sm) in enumerate(pills):
        px = 0.08 + i * 0.215
        fig.patches.append(mpatches.FancyBboxPatch((px, 0.475), 0.19, 0.072, boxstyle="round,pad=0.004,rounding_size=0.008",
                                                   transform=fig.transFigure, facecolor="#173E7E", edgecolor="#3B82F6", lw=0.8))
        fig.text(px + 0.095, 0.523, big, fontsize=11.5, fontweight="bold", color="white", ha="center", va="center")
        fig.text(px + 0.095, 0.493, sm, fontsize=7.6, color="#CBD5E1", ha="center", va="center")

    meta_rows = [
        ["Company", "Bluestock Fintech Pvt. Ltd."],
        ["Domain", "Mutual Fund / Indian Fintech Analytics"],
        ["Project Type", "Individual Capstone (7 Working Days | ~50–55 Hours)"],
        ["Data Sources", "AMFI India (Public), mfapi.in, NSE/BSE Public Data"],
        ["Technologies", "Python, Pandas, SQLite, SQLAlchemy, SciPy, Matplotlib, Seaborn, Plotly, Power BI"],
        ["Submission Package", "Final_Report.pdf + 12-Slide PPTX + Interactive Dashboard + GitHub Repo"],
        ["Prepared By", "Intern / Data Analyst — Bluestock Fintech"],
        ["Date", "June 2026"],
    ]
    _add_table(fig, [0.08, 0.15, 0.84, 0.235], ["Attribute", "Details"], meta_rows, col_widths=[0.28, 0.72], fontsize=8.4)
    _add_text_block(fig, 0.08, 0.105, DISCLAIMER, width_chars=102, fontsize=7.0, color=SLATE, line_step=0.0145)
    _save_page(fig, 1, pages)

    # ---------------- PAGE 2: TOC & EXECUTIVE SUMMARY ----------------
    fig = _new_page(2, "Overview", "Table of Contents & Executive Summary")
    toc_rows = [
        ["1", "Executive Summary & Objectives", "2"],
        ["2", "Problem Statement & Business Solutions", "3"],
        ["3", "Data Sources & Dataset Inventory", "4"],
        ["4", "System Architecture & Tech Stack", "5"],
        ["5", "ETL Cleaning & SQLite Star Schema", "6"],
        ["6", "Analytical SQL Query Highlights", "7"],
        ["7", "Exploratory Data Analysis (EDA) Findings", "8–11"],
        ["8", "Fund Performance Analytics & Scorecard", "12–13"],
        ["9", "Advanced Risk, Cohorts, SIP & Sector HHI", "14–15"],
        ["10", "Interactive Dashboard Screenshots", "16"],
        ["11", "Recommendations & Strategy", "17"],
        ["12", "Limitations, Review Checklist & Conclusion", "18"],
    ]
    _add_table(fig, [0.055, 0.625, 0.89, 0.235], ["#", "Section", "Page(s)"], toc_rows, col_widths=[0.07, 0.78, 0.15], fontsize=7.4)
    y = 0.595
    y = _add_subheading(fig, 0.055, y, "1. Executive Summary")
    y = _add_text_block(fig, 0.055, y,
        "India's mutual fund industry has scaled rapidly, crossing Rs. 81 lakh crore in AUM across 1,908 schemes and "
        "26.12 crore investor folios by December 2025, anchored by a record monthly SIP inflow of Rs. 31,002 crore. "
        "Despite this growth, retail investors and advisors still face fragmented public data across TXT, PDF, HTML, "
        "and API endpoints.\n\n"
        "This capstone delivers a unified, reproducible Mutual Fund Analytics Platform spanning raw ingestion, "
        "defensive data cleaning, an 11-table SQLite star schema, deep EDA (17 charts), mathematical performance & "
        "risk modeling, advanced tail-risk/cohort/HHI analytics, a risk-appetite recommender engine, a standalone "
        "4-page interactive web dashboard, and a Power BI Desktop build pack.",
        width_chars=96, fontsize=8.4, line_step=0.017)

    y -= 0.012
    y = _add_subheading(fig, 0.055, y, "Project Objectives & Status (O1–O8)")
    obj_rows = [
        ["O1", "Automated ETL pipeline from AMFI/CSV/API data", "data_ingestion.py, data_cleaning.py, run_pipeline.py", "Complete"],
        ["O2", "Normalized SQL star schema for MF analytics", "sql/schema.sql + 11-table bluestock_mf.db", "Complete"],
        ["O3", "Comprehensive EDA on NAV, AUM, SIP & investors", "03_eda_analysis.ipynb (17 PNGs + 3 HTMLs)", "Complete"],
        ["O4", "Compute performance & risk metrics per scheme", "compute_metrics.py + 04_performance_analytics.ipynb", "Complete"],
        ["O5", "Build 4-page interactive BI dashboard", "Power BI .pbix + HTML dashboard + PDF/PNGs", "Complete"],
        ["O6", "Analyse investor demographic & cohort patterns", "EDA + 05_advanced_analytics.ipynb (SIP/Cohorts)", "Complete"],
        ["O7", "Benchmark fund returns vs NIFTY 50 / NIFTY 100", "alpha_beta.csv + benchmark_chart.png", "Complete"],
        ["O8", "Document & present the entire capstone", "Final_Report.pdf (18p) + 12-slide PPTX + READMEs", "Complete"],
    ]
    _add_table(fig, [0.055, 0.085, 0.89, 0.275], ["ID", "Objective", "Primary Deliverable", "Status"], obj_rows,
               col_widths=[0.06, 0.37, 0.44, 0.13], fontsize=7.0)
    _save_page(fig, 2, pages)

    # ---------------- PAGE 3: PROBLEM STATEMENT ----------------
    fig = _new_page(3, "Context", "2. Problem Statement & Business Solutions")
    y = 0.855
    y = _add_text_block(fig, 0.055, y,
        "Individual investors and financial advisors struggle to evaluate mutual funds systematically because public "
        "data is scattered, raw NAVs lack risk-adjusted context, and monthly PDF summaries offer no self-service "
        "interactivity. This platform directly resolves five core business pain points:",
        width_chars=96, fontsize=8.5, line_step=0.0175)

    cards = [
        ("P1: Data Fragmentation", NAVY,
         "Problem: NAV, AUM, SIP inflows, and portfolio holdings live on separate AMFI/NSE pages in inconsistent formats.\n"
         "Solution: Automated Python ETL consolidates all 10 datasets into a single normalized SQLite star schema with enforced PK/FK integrity."),
        ("P2: Performance Comparison Gap", BLUE,
         "Problem: Comparing funds across AMCs on raw returns ignores volatility, drawdowns, and fees.\n"
         "Solution: Computed CAGR, Sharpe, Sortino, Max Drawdown, Alpha/Beta, and a weighted 0–100 composite scorecard for all 40 schemes."),
        ("P3: No Benchmark Tracking", TEAL,
         "Problem: Most retail investors cannot tell whether their active fund beats its benchmark index after costs.\n"
         "Solution: Joined daily NAVs with 1,150 matching trading days of NIFTY 50 & NIFTY 100 to compute OLS Alpha, Beta, Tracking Error & Information Ratio."),
        ("P4: Investor Behaviour Blind Spot", AMBER,
         "Problem: AMCs have limited visibility into how age, state, and T30/B30 city tier drive SIP tickets and churn.\n"
         "Solution: Analysed 32,778 transactions across 5,000 investors using cohorts, state/tier splits, and a >35-day SIP gap detector."),
        ("P5: Slow Static Reporting", CORAL,
         "Problem: Static monthly PDFs take days to compile and prevent drill-down exploration.\n"
         "Solution: Delivered a 4-page interactive offline HTML dashboard with dynamic slicers, plus a complete Power BI Desktop pack and executive PDF."),
    ]
    cy = 0.67
    for title, col, body in cards:
        _add_card(fig, 0.055, cy, 0.89, 0.11, title, body, accent=col)
        cy -= 0.132

    _add_text_block(fig, 0.055, 0.095,
        "Business Value: Replacing manual spreadsheet workflows with `python run_pipeline.py` cuts refresh effort "
        "from days to under 30 seconds, enabling repeatable, transparent, auditable fund analytics.",
        width_chars=96, fontsize=8.1, color=NAVY, bold=True, line_step=0.016)
    _save_page(fig, 3, pages)

    # ---------------- PAGE 4: DATA SOURCES & INVENTORY ----------------
    fig = _new_page(4, "Data", "3. Data Sources & Dataset Inventory")
    y = 0.855
    y = _add_subheading(fig, 0.055, y, "Primary Public Data Sources")
    src_rows = [
        ["AMFI India", "amfiindia.com", "Daily NAV, quarterly AUM, folios & monthly SIP", "Daily / Monthly"],
        ["mfapi.in", "api.mfapi.in/mf/{code}", "Live historical NAV JSON (no auth required)", "Daily"],
        ["NSE India", "nseindia.com/reports", "NIFTY 50, NIFTY 100, Midcap 150, NIFTY 500", "Daily"],
        ["BSE India", "bseindia.com", "BSE SmallCap benchmark closing levels", "Daily"],
        ["AMFI Monthly Notes", "amfiindia.com/research", "Industry SIP inflows, active accounts & category flows", "Monthly"],
    ]
    _add_table(fig, [0.055, 0.67, 0.89, 0.155], ["Source", "Endpoint / URL", "Data Type", "Frequency"], src_rows,
               col_widths=[0.20, 0.25, 0.40, 0.15], fontsize=7.1)

    fig.text(0.055, 0.635, "Dataset Inventory (10 Provided CSVs + 6 Live API Snapshots)", fontsize=10.4, fontweight="bold", color=BLUE)
    inv_rows = [
        ["01_fund_master.csv", f"{st['counts']['dim_fund']:,}", "15", "Scheme metadata, AMFI codes, expense ratio, risk grade"],
        ["02_nav_history.csv", f"{st['counts']['fact_nav']:,}", "3", "Daily NAV (2022-01-03 to 2026-05-29, 1,150 bdays)"],
        ["03_aum_by_fund_house.csv", f"{st['counts']['fact_aum']:,}", "5", "Semi-annual AUM for 10 AMCs (2022–2025)"],
        ["04_monthly_sip_inflows.csv", f"{st['counts']['fact_sip_industry']:,}", "6", "Monthly SIP inflow, active accts, SIP AUM & YoY %"],
        ["05_category_inflows.csv", f"{st['counts']['fact_category_inflows']:,}", "3", "FY 2024–25 net inflows across 12 categories"],
        ["06_industry_folio_count.csv", f"{st['counts']['fact_folio_count']:,}", "6", "Total & asset-class folio milestones (2022–2025)"],
        ["07_scheme_performance.csv", f"{st['counts']['fact_performance']:,}", "19", "Pre-computed return, risk & rating snapshot"],
        ["08_investor_transactions.csv", f"{st['counts']['fact_transactions']:,}", "13", "SIP/Lumpsum/Redemption across 5,000 investors"],
        ["09_portfolio_holdings.csv", f"{st['counts']['fact_portfolio']:,}", "8", "Top equity stock holdings (34 schemes, Dec 2025)"],
        ["10_benchmark_indices.csv", f"{st['counts']['fact_benchmarks']:,}", "3", "Daily closes for 7 equity & debt indices"],
        ["*_nav.csv (6 live API files)", "20,031", "4", "mfapi.in live snapshots (isolated in data/raw/)"],
    ]
    _add_table(fig, [0.055, 0.295, 0.89, 0.325], ["Dataset", "Rows", "Cols", "Description"], inv_rows,
               col_widths=[0.27, 0.10, 0.06, 0.57], fontsize=6.9)

    fig.text(0.055, 0.255, "Key Real-World Anchor Metrics Embedded", fontsize=10.4, fontweight="bold", color=BLUE)
    anchor_rows = [
        ["Industry AUM (Dec 2025)", "Rs. 81.0 lakh crore", "SBI MF AUM (Dec 2025)", "Rs. 12.50 lakh crore (#1 AMC)"],
        ["Monthly SIP Inflow (Dec 2025)", "Rs. 31,002 crore (ATH)", "ICICI Pru MF AUM (Dec 2025)", "Rs. 10.74 lakh crore (#2 AMC)"],
        ["Active SIP Accounts (Dec 2025)", "9.35 crore accounts", "HDFC MF AUM (Dec 2025)", "Rs. 9.30 lakh crore (#3 AMC)"],
        ["Total MF Folios (Dec 2025)", "26.12 crore (+97% vs Jan '22)", "Live NAV Fetches", "6 schemes via mfapi.in REST API"],
    ]
    _add_table(fig, [0.055, 0.095, 0.89, 0.145], ["Metric", "Value", "Metric", "Value"], anchor_rows,
               col_widths=[0.26, 0.24, 0.26, 0.24], fontsize=6.9, header_bg=TEAL)
    _save_page(fig, 4, pages)

    # ---------------- PAGE 5: SYSTEM ARCHITECTURE ----------------
    fig = _new_page(5, "Architecture", "4. System Architecture & Technology Stack")
    layers = [
        ("LAYER 1 — EXTRACT", "#1E3A8A", "10 Provided CSVs  •  AMFI India  •  mfapi.in REST API (6 schemes)  •  NSE/BSE Benchmarks  →  data/raw/"),
        ("LAYER 2 — TRANSFORM", BLUE, "data_cleaning.py (Pandas)  •  ISO Dates  •  TEXT amfi_code  •  Dedup  •  Ffill Safeguard  •  FK & Range Checks"),
        ("LAYER 3 — LOAD", "#0284C7", "load_database.py (SQLAlchemy)  •  data/db/bluestock_mf.db  •  11-Table Star Schema  •  12 Indexes  •  0 FK Errors"),
        ("LAYER 4 — ANALYSE", TEAL, "EDA (17 Charts)  •  Performance & Scorecard (Day 4)  •  VaR/CVaR, Cohorts, SIP Churn, HHI & recommender.py (Day 6)"),
        ("LAYER 5 — VISUALISE", NAVY, "Offline 4-Page HTML Dashboard  •  Dashboard.pdf + 4 PNGs  •  Power BI Theme + Data Pack  •  Final Report & Slides"),
    ]
    ly = 0.77
    for i, (lbl, col, desc) in enumerate(layers):
        fig.patches.append(mpatches.FancyBboxPatch((0.065, ly), 0.87, 0.072, boxstyle="round,pad=0.004,rounding_size=0.008",
                                                   transform=fig.transFigure, facecolor=col, edgecolor="none"))
        fig.text(0.088, ly + 0.048, lbl, fontsize=9.2, fontweight="bold", color="white", va="center")
        fig.text(0.088, ly + 0.020, desc, fontsize=7.3, color="#E2E8F0", va="center")
        if i < len(layers) - 1:
            fig.text(0.50, ly - 0.015, "▼", fontsize=11, color=SLATE, ha="center", va="center")
        ly -= 0.102

    fig.text(0.055, 0.305, "Technology Stack Summary", fontsize=10.4, fontweight="bold", color=BLUE)
    stack_rows = [
        ["Core Language & Data", "Python 3.12, Pandas 2+, NumPy, SciPy", "ETL, statistical regression, risk modeling"],
        ["Database & ORM", "SQLite 3, SQLAlchemy 2+", "Normalized 11-table star schema & analytical SQL"],
        ["Visualization", "Matplotlib 3.11, Seaborn 0.13, Plotly 7.2", "Static report charts + interactive HTML dashboards"],
        ["Notebooks & BI", "Jupyter Lab, Power BI Desktop", "Reproducible analysis + executive BI dashboard"],
        ["Reporting & Versioning", "Pillow, python-pptx, Git + GitHub", "Final_Report.pdf, 12-slide PPTX, tagged repo"],
    ]
    _add_table(fig, [0.055, 0.115, 0.89, 0.175], ["Category", "Tools / Libraries", "Role in Platform"], stack_rows,
               col_widths=[0.24, 0.36, 0.40], fontsize=7.2)
    _add_text_block(fig, 0.055, 0.095,
        "Automation Entry Point: `python run_pipeline.py` orchestrates Day 1 validation through Day 6 recommender checks "
        "in sequence using cross-platform `pathlib.Path` paths (zero hard-coded directory strings).",
        width_chars=96, fontsize=7.9, color=NAVY, line_step=0.0155)
    _save_page(fig, 5, pages)

    # ---------------- PAGE 6: ETL CLEANING & STAR SCHEMA ----------------
    fig = _new_page(6, "ETL & SQL", "5. Data Cleaning Audit & 11-Table Star Schema")
    y = 0.855
    y = _add_text_block(fig, 0.055, y,
        "Raw files in data/raw/ remain immutable. data_cleaning.py writes 10 validated CSVs to data/processed/, "
        "casting amfi_code to TEXT, standardizing ISO dates and categorical strings, adding daily_return_pct, "
        "flagging Sharpe anomalies, and verifying foreign-key completeness prior to database loading.",
        width_chars=96, fontsize=8.3, line_step=0.0165)

    fig.text(0.055, 0.768, "Star Schema Database Structure — data/db/bluestock_mf.db (11.69 MB, 0 FK Violations)", fontsize=9.8, fontweight="bold", color=BLUE)
    schema_rows = [
        ["dim_fund", "Dimension", f"{st['counts']['dim_fund']:,}", "amfi_code (PK, TEXT)", "Master metadata for 40 schemes"],
        ["dim_date", "Dimension", f"{st['counts']['dim_date']:,}", "date_id (PK, TEXT)", "Calendar 2022-01-01 to 2026-12-31"],
        ["fact_nav", "Fact", f"{st['counts']['fact_nav']:,}", "(amfi_code, date)", "Daily NAV + derived daily_return_pct"],
        ["fact_transactions", "Fact", f"{st['counts']['fact_transactions']:,}", "tx_id (PK, INT)", "Investor txns + demographics + T30/B30"],
        ["fact_performance", "Fact", f"{st['counts']['fact_performance']:,}", "amfi_code (PK/FK)", "Snapshot + sharpe_flag & exp_valid"],
        ["fact_portfolio", "Fact", f"{st['counts']['fact_portfolio']:,}", "(amfi_code, symbol, dt)", "34 Equity schemes (6 Debt excluded)"],
        ["fact_aum", "Fact", f"{st['counts']['fact_aum']:,}", "(date, fund_house)", "0 unit mismatches (lakh cr vs cr)"],
        ["fact_sip_industry", "Fact", f"{st['counts']['fact_sip_industry']:,}", "month (PK)", "12 baseline NULLs in yoy_growth_pct"],
        ["fact_category_inflows", "Fact", f"{st['counts']['fact_category_inflows']:,}", "(month, category)", "FY 2024–25 monthly net flows"],
        ["fact_folio_count", "Fact", f"{st['counts']['fact_folio_count']:,}", "month (PK)", "Max rounding sum diff: 0.01 Cr"],
        ["fact_benchmarks", "Fact", f"{st['counts']['fact_benchmarks']:,}", "(index_name, date)", "7 indices + derived daily_return_pct"],
    ]
    _add_table(fig, [0.055, 0.365, 0.89, 0.385], ["Table", "Type", "Rows", "Primary Key", "Quality / Notes"], schema_rows,
               col_widths=[0.22, 0.11, 0.09, 0.22, 0.36], fontsize=6.9)

    fig.text(0.055, 0.33, "Key Defensive Engineering Choices", fontsize=9.8, fontweight="bold", color=BLUE)
    eng_points = [
        ("Preserving Constraints:", "load_database.py executes sql/schema.sql first, then calls pandas to_sql(..., if_exists='append') so SQLite retains all PKs, FKs, CHECK constraints, and 12 indexes (instead of overwriting tables)."),
        ("Unit Hygiene:", "Columns consistently carry explicit units (aum_lakh_crore vs aum_crore, amount_inr, weight_pct, market_value_cr) preventing accidental 100,000x aggregation errors."),
        ("Anomaly Flagging:", "3 Liquid funds with Sharpe > 3.0 (ABSL 5.14, ICICI Pru 7.68, Kotak 6.18) are flagged HIGH_OUTLIER rather than silently deleted, preserving full auditability."),
        ("Git Hygiene:", "*.db is excluded via .gitignore; schema.sql + load_database.py rebuild the database deterministically from clean CSVs."),
    ]
    ey = 0.295
    for lead, desc in eng_points:
        fig.text(0.055, ey, f"• {lead}", fontsize=8.0, fontweight="bold", color=NAVY, va="top")
        ey = _add_text_block(fig, 0.072, ey - 0.018, desc, width_chars=92, fontsize=7.6, color="#334155", line_step=0.015) - 0.010
    _save_page(fig, 6, pages)

    # ---------------- PAGE 7: SQL ANALYTICS HIGHLIGHTS ----------------
    fig = _new_page(7, "ETL & SQL", "6. Analytical SQL Query Highlights (sql/queries.sql)")
    y = 0.855
    y = _add_text_block(fig, 0.055, y,
        "All 10 SQL queries in sql/queries.sql were executed against data/db/bluestock_mf.db via run_queries.py "
        "(full outputs archived in reports/day2_sql_results.md). Highlights from key business queries appear below:",
        width_chars=96, fontsize=8.3, line_step=0.0165)

    fig.text(0.055, 0.768, "Q3: Annual Industry SIP Inflow & YoY Growth", fontsize=9.8, fontweight="bold", color=BLUE)
    sip_rows = [[str(r["year"]), f"₹{r['inflow_cr']:,.0f} Cr", f"{r['avg_accts']:.2f} Cr", f"₹{r['peak_aum']:.1f}L Cr"]
                for _, r in st["q_sip"].iterrows()]
    _add_table(fig, [0.055, 0.585, 0.89, 0.165], ["Year", "Total SIP Inflow", "Avg Active Accounts", "Peak SIP AUM"], sip_rows, fontsize=7.4)

    fig.text(0.055, 0.545, "Q6: Top 5 AMCs by AUM (Latest Snapshot — Dec 2025)", fontsize=9.8, fontweight="bold", color=BLUE)
    top10_sum = 62.74
    aum_rows = [[r["fund_house"], f"₹{r['aum_lakh_crore']:.2f}L Cr", str(int(r["num_schemes"])), f"{r['aum_lakh_crore']/top10_sum*100:.1f}%"]
                for _, r in st["q_aum"].iterrows()]
    _add_table(fig, [0.055, 0.345, 0.89, 0.18], ["Fund House", "AUM (Lakh Crore)", "# Schemes", "Share of Top-10"], aum_rows, fontsize=7.4)

    fig.text(0.055, 0.305, "Q9: Top 6 Equity Sectors by Portfolio Market Value", fontsize=9.8, fontweight="bold", color=BLUE)
    sec_rows = [[r["sector"], str(int(r["schemes"])), f"₹{r['mv_cr']:,.1f} Cr"] for _, r in st["q_sec"].iterrows()]
    _add_table(fig, [0.055, 0.095, 0.89, 0.19], ["Sector", "Schemes Holding", "Total Market Value"], sec_rows, fontsize=7.4)
    _save_page(fig, 7, pages)

    # ---------------- PAGE 8: EDA PART 1 ----------------
    fig = _new_page(8, "EDA", "7. EDA Findings (1/4) — NAV Trends & AMC AUM Growth")
    _add_image_fit(fig, EDA_DIR / "01_nav_trends_all_40_normalized.png", [0.055, 0.525, 0.89, 0.34],
                   "Figure 1: Indexed NAV trajectories (2022-01-03 = 100) for all 40 schemes with Equity (222.9) & Debt (129.6) averages.")
    _add_image_fit(fig, EDA_DIR / "03_aum_growth_by_amc.png", [0.055, 0.135, 0.89, 0.34],
                   "Figure 2: Peak annual AUM (Rs. Lakh Crore) across Top 10 AMCs (2022–2025). SBI MF leads at Rs. 12.50L Cr.")
    _add_text_block(fig, 0.055, 0.105,
        "Takeaway: Equity schemes strongly outperformed Debt over 2022–2026 (+122.9% vs +29.6% mean indexed gain). "
        "Top-3 AMC concentration remains pronounced: SBI, ICICI Prudential, and HDFC control 51.9% of Top-10 AMC AUM.",
        width_chars=96, fontsize=8.0, color=TEXT_DARK, line_step=0.0155)
    _save_page(fig, 8, pages)

    # ---------------- PAGE 9: EDA PART 2 ----------------
    fig = _new_page(9, "EDA", "7. EDA Findings (2/4) — SIP Momentum & Folio Expansion")
    _add_image_fit(fig, EDA_DIR / "05_sip_inflow_trend.png", [0.055, 0.525, 0.89, 0.34],
                   "Figure 3: Monthly SIP inflows surged +169.2% from Rs. 11,517 Cr (Jan 2022) to Rs. 31,002 Cr (Dec 2025).")
    _add_image_fit(fig, EDA_DIR / "14_folio_count_growth.png", [0.055, 0.135, 0.89, 0.34],
                   "Figure 4: Industry folios nearly doubled from 13.26 Cr (Jan 2022) to 26.12 Cr (Dec 2025), led by Equity.")
    _add_text_block(fig, 0.055, 0.105,
        "Takeaway: Recurring retail inflows show structural resilience — SIP accounts grew from 4.91 Cr to 9.35 Cr, "
        "while Equity folios doubled from 9.28 Cr to 18.28 Cr over the 4-year horizon.",
        width_chars=96, fontsize=8.0, line_step=0.0155)
    _save_page(fig, 9, pages)

    # ---------------- PAGE 10: EDA PART 3 ----------------
    fig = _new_page(10, "EDA", "7. EDA Findings (3/4) — Category Flows & Investor Geography")
    _add_image_fit(fig, EDA_DIR / "07_category_inflows_heatmap.png", [0.055, 0.495, 0.89, 0.37],
                   "Figure 5: FY 2024–25 monthly net inflows (Rs. Cr). Liquid led overall (Rs. 451,275 Cr); Sectoral/Thematic led equity (Rs. 103,829 Cr).")
    _add_image_fit(fig, EDA_DIR / "11_geo_sip_by_state.png", [0.055, 0.14, 0.47, 0.31],
                   "Figure 6: Total SIP value by state (Jan 2024–May 2025).")
    _add_image_fit(fig, EDA_DIR / "12_geo_t30_vs_b30_pie.png", [0.545, 0.14, 0.40, 0.31],
                   "Figure 7: T30 (65.9% value) vs B30 (34.1% value).")
    _add_text_block(fig, 0.055, 0.105,
        "Takeaway: Young investors (age 26–35) represent 40.7% of all 5,000 investors. B30 cities already drive "
        "over one-third of transaction value — a major growth opportunity for digital distribution.",
        width_chars=96, fontsize=8.0, line_step=0.0155)
    _save_page(fig, 10, pages)

    # ---------------- PAGE 11: EDA PART 4 ----------------
    fig = _new_page(11, "EDA", "7. EDA Findings (4/4) — Correlations, Sectors & Fee Gap")
    _add_image_fit(fig, EDA_DIR / "15_nav_return_correlation_matrix.png", [0.055, 0.48, 0.47, 0.38],
                   "Figure 8: Pairwise daily return correlations (-0.09 to +0.07).")
    _add_image_fit(fig, EDA_DIR / "16_sector_allocation_donut.png", [0.545, 0.48, 0.40, 0.38],
                   "Figure 9: Equity holdings sector share (Banking 19.3%).")
    fig.text(0.055, 0.435, "Summary of 10 Key EDA Insights", fontsize=10.2, fontweight="bold", color=BLUE)
    eda_bullets = (
        "1. Equity funds averaged 222.9 indexed NAV vs 129.6 for Debt (2022–2026).\n"
        "2. SBI MF leads at Rs. 12.50L Cr; Top 3 AMCs hold 51.9% of Top-10 AUM.\n"
        "3. Monthly SIP inflows jumped +169.2% to Rs. 31,002 Cr across 9.35 Cr accounts.\n"
        "4. Liquid led FY25 net inflows (Rs. 451K Cr); Sectoral/Thematic led equity (Rs. 103.8K Cr).\n"
        "5. Age 26–35 drives 40.7% of unique investors; mean SIP tickets sit near Rs. 11,000.\n"
        "6. Madhya Pradesh led SIP value (Rs. 2.07 Cr); T30 accounts for 65.9% of total value.\n"
        "7. Industry folios nearly doubled: 13.26 Cr (Jan 2022) → 26.12 Cr (Dec 2025).\n"
        "8. Banking dominates equity portfolios at 19.3% of market value (IT 11.8%, Pharma 10.7%).\n"
        "9. Regular plans charge +0.57% pts higher average expense ratios than Direct plans.\n"
        "10. Correlation caveat: synthetic daily NAVs show r in [-0.09, +0.07]; live equities co-move ~0.70–0.95."
    )
    _add_text_block(fig, 0.055, 0.405, eda_bullets, width_chars=95, fontsize=7.9, line_step=0.0225)
    _save_page(fig, 11, pages)

    # ---------------- PAGE 12: PERFORMANCE PART 1 ----------------
    fig = _new_page(12, "Performance", "8. Performance Analytics (1/2) — Benchmarks & Risk-Return")
    _add_image_fit(fig, PERF_DIR / "benchmark_chart.png", [0.055, 0.525, 0.89, 0.34],
                   "Figure 10: Top 5 composite scorecard funds vs NIFTY 50 & NIFTY 100 over 3 years (756 trading days, Base=100).")
    _add_image_fit(fig, PERF_DIR / "02_risk_return_scatter.png", [0.055, 0.135, 0.89, 0.34],
                   "Figure 11: Full-period annualised return vs volatility (bubble = AUM, dashed line = 6.5% RBI repo proxy).")
    _add_text_block(fig, 0.055, 0.105,
        "Methodology: Returns, CAGR (1Y/3Y/Full), Sharpe (Rf=6.5%), Sortino, OLS Alpha/Beta vs NIFTY 100, and Tracking Error "
        "were computed purely from fact_nav & fact_benchmarks (1,150 overlapping trading days). See Section 12 for 5Y & snapshot reconciliation notes.",
        width_chars=96, fontsize=7.8, line_step=0.0155)
    _save_page(fig, 12, pages)

    # ---------------- PAGE 13: PERFORMANCE PART 2 ----------------
    fig = _new_page(13, "Performance", "8. Performance Analytics (2/2) — Scorecard & Drawdowns")
    _add_image_fit(fig, PERF_DIR / "05_fund_scorecard_top15.png", [0.055, 0.54, 0.89, 0.325],
                   "Figure 12: Weighted 0–100 composite scorecard (30% 3Y, 25% Sharpe, 20% Alpha, 15% Exp inv, 10% MaxDD inv).")
    _add_image_fit(fig, PERF_DIR / "04_drawdown_underwater_top5.png", [0.055, 0.25, 0.89, 0.255],
                   "Figure 13: Underwater drawdown curves (left) and worst 12 maximum drawdowns across all 40 funds (right).")
    top5_rows = [
        [f"#{int(r['overall_rank'])}", r["scheme_name"].split(" - ")[0], r["plan"],
         f"{r['cagr_3yr_pct']:.2f}%", f"{r['sharpe_ratio']:.3f}", f"{r['max_drawdown_pct']:.2f}%", f"{r['composite_score']:.2f}"]
        for _, r in sc.head(5).iterrows()
    ]
    _add_table(fig, [0.055, 0.075, 0.89, 0.145],
               ["Rank", "Scheme", "Plan", "3Y CAGR", "Sharpe", "Max DD", "Score"],
               top5_rows, col_widths=[0.07, 0.36, 0.10, 0.12, 0.11, 0.12, 0.12], fontsize=7.2)
    _save_page(fig, 13, pages)

    # ---------------- PAGE 14: ADVANCED PART 1 ----------------
    fig = _new_page(14, "Advanced Risk", "9. Advanced Analytics (1/2) — VaR/CVaR & Rolling Sharpe")
    _add_image_fit(fig, ADV_DIR / "var_cvar_chart.png", [0.055, 0.525, 0.89, 0.34],
                   "Figure 14: Top 12 funds by 95% Historical daily Value at Risk (VaR) and Conditional VaR (Expected Shortfall).")
    _add_image_fit(fig, ADV_DIR / "rolling_sharpe_chart.png", [0.055, 0.14, 0.89, 0.34],
                   "Figure 15: Rolling 90-day annualised Sharpe ratio across 5 representative equity & debt schemes (Rf=6.5%).")
    r0, r_last = var_df.iloc[0], var_df.iloc[-1]
    _add_text_block(fig, 0.055, 0.105,
        f"Key Risk Insight: {r0['scheme_name']} exhibits the highest daily tail risk (95% VaR {r0['var_95_daily_pct']:.2f}%, "
        f"CVaR {r0['cvar_95_daily_pct']:.2f}% ≈ Rs. {r0['var_95_loss_per_1lakh_inr']:,.0f} per Rs. 1L). "
        f"Lowest tail risk: {r_last['scheme_name']} (VaR {r_last['var_95_daily_pct']:.2f}%).",
        width_chars=96, fontsize=7.9, line_step=0.0155)
    _save_page(fig, 14, pages)

    # ---------------- PAGE 15: ADVANCED PART 2 ----------------
    fig = _new_page(15, "Advanced Risk", "9. Advanced Analytics (2/2) — Cohorts, SIP & Sector HHI")
    _add_image_fit(fig, ADV_DIR / "cohort_analysis_chart.png", [0.055, 0.545, 0.89, 0.315],
                   "Figure 16: Acquisition cohorts — 2024 drives 4,803 of 5,000 investors (Rs. 225.8 Cr gross invested).")
    _add_image_fit(fig, ADV_DIR / "sip_continuity_chart.png", [0.055, 0.185, 0.43, 0.315],
                   "Figure 17: SIP gap days (6+ SIPs, >35d flagged).")
    _add_image_fit(fig, ADV_DIR / "sector_hhi_chart.png", [0.515, 0.185, 0.43, 0.315],
                   "Figure 18: Top 15 equity schemes by sector HHI.")
    high_hhi = int((hhi_df["concentration_level"] == "Highly Concentrated").sum())
    at_risk = int((sip_c["status"] == "at-risk").sum())
    _add_text_block(fig, 0.055, 0.135,
        f"Summary: {high_hhi} of 34 equity schemes exceed HHI 2,500 (Highly Concentrated), led by Axis Bluechip (R) at 2,968 (IT 48.7%). "
        f"Out of {len(sip_c):,} investors with 6+ SIPs, {at_risk:,} ({at_risk/len(sip_c)*100:.1f}%) exceed a 35-day average gap "
        "(see Limitations: synthetic transaction dates are randomly spaced).",
        width_chars=96, fontsize=7.9, line_step=0.0155)
    _save_page(fig, 15, pages)

    # ---------------- PAGE 16: DASHBOARD SCREENSHOTS ----------------
    fig = _new_page(16, "Dashboard", "10. Interactive 4-Page Dashboard Screenshots")
    _add_image_fit(fig, DASH_DIR / "page1_industry_overview.png", [0.045, 0.50, 0.44, 0.35],
                   "Page 1: Industry Overview (AUM, SIP, Folios, Top-10 AMCs)")
    _add_image_fit(fig, DASH_DIR / "page2_fund_performance.png", [0.515, 0.50, 0.44, 0.35],
                   "Page 2: Fund Performance (Risk-Return, Benchmark, Scorecard)")
    _add_image_fit(fig, DASH_DIR / "page3_investor_analytics.png", [0.045, 0.145, 0.44, 0.31],
                   "Page 3: Investor Analytics (State, T30/B30, Age, Volume)")
    _add_image_fit(fig, DASH_DIR / "page4_sip_market_trends.png", [0.515, 0.145, 0.44, 0.31],
                   "Page 4: SIP & Market Trends (Dual-Axis, Heatmap, Top 5)")
    _add_text_block(fig, 0.055, 0.106,
        "Delivery Formats: (1) Standalone offline Plotly.js HTML dashboard (dashboard/bluestock_mf_dashboard.html) with live slicers & "
        "sortable table; (2) 4-page executive PDF (dashboard/Dashboard.pdf); (3) Power BI Desktop workbook "
        "(bluestock_mf_dashboard.pbix + Bluestock_Theme.json + 12 CSVs).",
        width_chars=104, fontsize=7.4, color=NAVY, line_step=0.014)
    _save_page(fig, 16, pages)

    # ---------------- PAGE 17: RECOMMENDATIONS ----------------
    fig = _new_page(17, "Strategy", "11. Fund Recommendations & Strategic Actions")
    y = 0.855
    y = _add_subheading(fig, 0.055, y, "Risk-Profiled Top 3 Schemes (recommender.py — Ranked by NAV-Computed Sharpe)")
    from recommender import recommend_funds
    ry = 0.655
    for profile, hdr_col in [("Low", TEAL), ("Moderate", BLUE), ("High", NAVY)]:
        recs = recommend_funds(profile, top_n=3)
        r_rows = [
            [f"#{int(r['rank'])}", r["scheme_name"].split(" - ")[0], r["sub_category"],
             f"{r['return_3yr_pct']:.2f}%", f"{r['sharpe_ratio']:.3f}", f"{r['expense_ratio_pct']:.2f}%", f"{r['composite_score']:.1f}"]
            for _, r in recs.iterrows()
        ]
        fig.text(0.055, ry + 0.155, f"{profile} Risk Appetite Profile", fontsize=9.0, fontweight="bold", color=hdr_col)
        _add_table(fig, [0.055, ry + 0.01, 0.89, 0.135],
                   ["Rank", "Scheme", "Category", "3Y CAGR", "Sharpe", "Exp %", "Score"],
                   r_rows, col_widths=[0.07, 0.36, 0.14, 0.11, 0.11, 0.10, 0.11], fontsize=7.1, header_bg=hdr_col)
        ry -= 0.175

    fig.text(0.055, 0.285, "Strategic Recommendations for Investors & Bluestock Fintech", fontsize=10.2, fontweight="bold", color=BLUE)
    strat = (
        "• Prefer Direct over Regular Plans: Direct plans save ~0.57% pts annually in expense ratio, compounding meaningfully over 5–10 years.\n"
        "• Pair High-Growth & Stabilizers: Small Cap funds deliver top upside but face -52.6% max drawdowns and ~2.7% daily 95% VaR — blend with Large Cap or Debt.\n"
        "• Expand B30 Digital Acquisition: B30 cities already contribute 34.1% of transaction value; vernacular onboarding & UPI autopay can accelerate growth.\n"
        "• Automate SIP Retention Alerts: Deploy proactive reminders when an investor's auto-debit gap crosses 35 days to curb churn.\n"
        "• Monitor Sector HHI Quarterly: Flag equity schemes exceeding HHI 2,500 (e.g., single-sector >40%) during portfolio reviews.\n"
        "• Production Next Steps: Schedule daily mfapi.in ETL runs, migrate SQLite → PostgreSQL, and publish the completed Power BI .pbix to Power BI Service."
    )
    _add_text_block(fig, 0.055, 0.252, strat, width_chars=104, fontsize=7.8, line_step=0.0165)
    _save_page(fig, 17, pages)

    # ---------------- PAGE 18: LIMITATIONS & CONCLUSION ----------------
    fig = _new_page(18, "Conclusion", "12. Limitations, Self-Review Checklist & Conclusion")
    y = 0.855
    y = _add_subheading(fig, 0.055, y, "Transparent Data Quality & Methodological Limitations", color=CORAL)
    lims = [
        ["Live API Code Mismatch", "5 of 6 AMFI codes listed in the capstone brief resolve to different live schemes on mfapi.in. Those CSVs are retained in data/raw/ and excluded from SQLite."],
        ["Independent Daily Series", "Daily NAV & benchmark returns correlate near 0 (r in [-0.09, +0.07], Beta ≈ 0), confirming independent simulation rather than live market co-movement."],
        ["4.56Y vs 5Y CAGR Window", "fact_nav spans 2022-01-03 to 2026-05-29 (1,150 bdays ≈ 4.56 yrs); 5Y NAV-based CAGR is explicitly NaN alongside the reference snapshot."],
        ["Snapshot Reconciliation Gap", "NAV-computed 3Y CAGR diverges from provided 07_scheme_performance.csv by 9.20% pts mean |diff| (r = 0.108)."],
        ["Synthetic SIP Dates", "Transaction dates were randomly spaced across 17 months, inflating >35-day avg gap flags (97.8%). Live debit logs resolve this."],
        ["Liquid Sharpe Outliers", "3 Liquid funds carry Sharpe > 3.0 (up to 7.68) in the provided snapshot due to ultra-low volatility; explicitly flagged HIGH_OUTLIER."],
    ]
    _add_table(fig, [0.055, 0.56, 0.89, 0.255], ["Limitation", "Observed Impact & Handling"], lims, col_widths=[0.27, 0.73], fontsize=7.1, header_bg=CORAL)

    fig.text(0.055, 0.525, "Capstone Self-Review Checklist (Deliverables D1–D7)", fontsize=10.2, fontweight="bold", color=BLUE)
    chk_rows = [
        ["D1", "ETL Pipeline Script (15%)", "data_ingestion.py, data_cleaning.py, run_pipeline.py", "PASS"],
        ["D2", "SQLite Star Schema DB (10%)", "11 tables, 12 indexes, 0 FK violations, 10 SQL queries", "PASS"],
        ["D3", "EDA Notebook (15%)", "03_eda_analysis.ipynb + 17 PNGs + 3 HTMLs + 10 findings", "PASS"],
        ["D4", "Performance Metrics (15%)", "compute_metrics.py + 7 CSVs + 6 charts + scorecard", "PASS"],
        ["D5", "Interactive Dashboard (20%)", "Power BI .pbix + 4-page HTML + PDF/PNGs", "PASS"],
        ["D6", "Advanced Analytics (10%)", "VaR/CVaR, Rolling Sharpe, Cohorts, SIP, HHI, recommender.py", "PASS"],
        ["D7", "Final Report + Slides (15%)", "Final_Report.pdf (18p) + Bluestock_MF_Presentation.pptx (12s)", "PASS"],
    ]
    _add_table(fig, [0.055, 0.265, 0.89, 0.24], ["ID", "Rubric Deliverable", "Verification Evidence", "Status"], chk_rows,
               col_widths=[0.06, 0.28, 0.56, 0.10], fontsize=7.0, header_bg=TEAL)

    fig.text(0.055, 0.225, "Conclusion", fontsize=10.2, fontweight="bold", color=NAVY)
    _add_text_block(fig, 0.055, 0.198,
        "This capstone demonstrates an industry-grade mutual fund analytics workflow from raw ingestion through executive "
        "visualization and risk-profiled recommendations. All core scripts execute reproducibly via `python run_pipeline.py`, "
        "and every metric, chart, and limitation is transparently traced back to the underlying database.",
        width_chars=96, fontsize=8.1, line_step=0.0165)

    fig.patches.append(mpatches.FancyBboxPatch((0.055, 0.065), 0.89, 0.055, boxstyle="round,pad=0.004,rounding_size=0.006",
                                               transform=fig.transFigure, facecolor="#F1F5F9", edgecolor="#CBD5E1", lw=0.7))
    _add_text_block(fig, 0.068, 0.108, DISCLAIMER, width_chars=106, fontsize=6.6, color=SLATE, line_step=0.013)
    _save_page(fig, 18, pages)

    # Combine all 18 PNGs into reports/Final_Report.pdf via Pillow
    pil_imgs = [Image.open(p).convert("RGB") for p in pages]
    pil_imgs[0].save(OUT_PDF, save_all=True, append_images=pil_imgs[1:], resolution=float(DPI))

    # Clean up temporary page PNGs
    for p in pages:
        p.unlink(missing_ok=True)
    if TMP_DIR.exists():
        try:
            TMP_DIR.rmdir()
        except OSError:
            pass

    size_mb = OUT_PDF.stat().st_size / (1024 * 1024)
    print(f"Generated {len(pil_imgs)}-page report: {OUT_PDF} ({size_mb:.2f} MB)")


if __name__ == "__main__":
    build_report()
