"""Day 7: Generate the 12-slide executive deck Bluestock_MF_Presentation.pptx.

Follows the exact 12-slide blueprint specified in Bluestock_MF_Capstone_Project.pdf
(p. 16) using ``python-pptx`` with a cohesive Bluestock Fintech visual theme
(16:9 widescreen, Navy / Blue / Teal / Amber accents) and embedded real charts.
"""

from __future__ import annotations

from pathlib import Path
import pandas as pd
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from PIL import Image

PROJECT_ROOT = Path(__file__).resolve().parent
EDA_DIR = PROJECT_ROOT / "reports" / "charts" / "eda"
PERF_DIR = PROJECT_ROOT / "reports" / "charts" / "performance"
ADV_DIR = PROJECT_ROOT / "reports" / "charts" / "advanced"
DASH_DIR = PROJECT_ROOT / "dashboard" / "exports"
SCORECARD_CSV = PROJECT_ROOT / "data" / "processed" / "performance" / "fund_scorecard.csv"
OUT_PPTX = PROJECT_ROOT / "reports" / "Bluestock_MF_Presentation.pptx"

# Brand Colors
NAVY = RGBColor(15, 43, 91)       # #0F2B5B
BLUE = RGBColor(29, 91, 158)      # #1D5B9E
TEAL = RGBColor(13, 148, 136)     # #0D9488
AMBER = RGBColor(217, 119, 6)     # #D97706
CORAL = RGBColor(220, 38, 38)     # #DC2626
SLATE = RGBColor(100, 116, 139)   # #64748B
DARK = RGBColor(15, 23, 42)       # #0F172A
LIGHT_BG = RGBColor(248, 250, 252)
SOFT_BLUE = RGBColor(219, 234, 254)
WHITE = RGBColor(255, 255, 255)

SLIDE_W = Inches(13.333)
SLIDE_H = Inches(7.5)


def _bg(slide, color: RGBColor) -> None:
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = color


def _rect(slide, x, y, w, h, fill_color: RGBColor, line_color: RGBColor | None = None):
    shp = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, x, y, w, h)
    shp.fill.solid()
    shp.fill.fore_color.rgb = fill_color
    if line_color is None:
        shp.line.fill.background()
    else:
        shp.line.color.rgb = line_color
        shp.line.width = Pt(1)
    return shp


def _card(slide, x, y, w, h, accent: RGBColor = BLUE):
    shp = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, x, y, w, h)
    shp.adjustments[0] = 0.04
    shp.fill.solid()
    shp.fill.fore_color.rgb = WHITE
    shp.line.color.rgb = RGBColor(226, 232, 240)
    shp.line.width = Pt(1)
    _rect(slide, x, y, w, Inches(0.06), accent)
    return shp


def _text(slide, x, y, w, h, text: str, size: float = 13, bold: bool = False,
          color: RGBColor = DARK, align=PP_ALIGN.LEFT, valign=MSO_ANCHOR.TOP):
    tb = slide.shapes.add_textbox(x, y, w, h)
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = valign
    tf.margin_left = Inches(0.06)
    tf.margin_right = Inches(0.06)
    tf.margin_top = Inches(0.04)
    tf.margin_bottom = Inches(0.04)
    p = tf.paragraphs[0]
    p.alignment = align
    run = p.add_run()
    run.text = text
    run.font.name = "Calibri"
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color
    return tb


def _bullets(slide, x, y, w, h, items: list[str], size: float = 12.5, color: RGBColor = DARK, space_after: float = 7):
    tb = slide.shapes.add_textbox(x, y, w, h)
    tf = tb.text_frame
    tf.word_wrap = True
    for i, item in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(space_after)
        run = p.add_run()
        run.text = f"•  {item}"
        run.font.name = "Calibri"
        run.font.size = Pt(size)
        run.font.color.rgb = color
    return tb


def _chrome(slide, title: str, section: str, slide_num: int) -> None:
    """Consistent header bar, accent rule, and footer for content slides."""
    _bg(slide, LIGHT_BG)
    _rect(slide, Inches(0), Inches(0), SLIDE_W, Inches(0.88), NAVY)
    _rect(slide, Inches(0), Inches(0.88), SLIDE_W, Inches(0.06), TEAL)
    _text(slide, Inches(0.55), Inches(0.18), Inches(9.5), Inches(0.52), title, size=23, bold=True, color=WHITE, valign=MSO_ANCHOR.MIDDLE)
    _text(slide, Inches(10.2), Inches(0.24), Inches(2.6), Inches(0.4), section.upper(), size=10.5, bold=True, color=RGBColor(147, 197, 253), align=PP_ALIGN.RIGHT, valign=MSO_ANCHOR.MIDDLE)
    _rect(slide, Inches(0.55), Inches(7.08), Inches(12.23), Inches(0.015), RGBColor(203, 213, 225))
    _text(slide, Inches(0.55), Inches(7.11), Inches(9.0), Inches(0.3), "Bluestock Fintech  |  Mutual Fund Analytics Capstone  |  June 2026", size=9.5, color=SLATE)
    _text(slide, Inches(11.3), Inches(7.11), Inches(1.5), Inches(0.3), f"Slide {slide_num} / 12", size=9.5, bold=True, color=NAVY, align=PP_ALIGN.RIGHT)


def _pic_fit(slide, path: Path, x, y, max_w, max_h) -> None:
    """Place an image preserving aspect ratio centered inside (max_w, max_h)."""
    if not path.exists():
        _text(slide, x, y, max_w, max_h, f"Missing: {path.name}", color=CORAL, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)
        return
    with Image.open(path) as im:
        iw, ih = im.size
    ratio = min(max_w / iw, max_h / ih)
    w = int(iw * ratio)
    h = int(ih * ratio)
    ox = x + (max_w - w) // 2
    oy = y + (max_h - h) // 2
    slide.shapes.add_picture(str(path), ox, oy, width=w, height=h)


def build_deck() -> None:
    prs = Presentation()
    prs.slide_width = SLIDE_W
    prs.slide_height = SLIDE_H
    blank = prs.slide_layouts[6]
    sc = pd.read_csv(SCORECARD_CSV, dtype={"amfi_code": str})

    # ---------- SLIDE 1: TITLE SLIDE ----------
    s = prs.slides.add_slide(blank)
    _bg(s, NAVY)
    _rect(s, Inches(0), Inches(6.65), SLIDE_W, Inches(0.10), TEAL)
    _text(s, Inches(0.85), Inches(1.15), Inches(10), Inches(0.5), "BLUESTOCK FINTECH PVT. LTD.", size=14, bold=True, color=RGBColor(147, 197, 253))
    _text(s, Inches(0.85), Inches(1.90), Inches(11.4), Inches(1.8), "Mutual Fund Analytics Platform", size=44, bold=True, color=WHITE)
    _text(s, Inches(0.85), Inches(3.25), Inches(10.8), Inches(0.8), "End-to-End Data Engineering, ETL Pipeline, Risk Modeling & Interactive Dashboard", size=19, color=RGBColor(203, 213, 225))

    for i, (big, sm) in enumerate([("40", "Mutual Fund Schemes"), ("10", "Datasets / AMCs"), ("87K+", "Analytical Rows"), ("4.5+ Yrs", "NAV History")]):
        cx = Inches(0.85 + i * 2.95)
        _rect(s, cx, Inches(4.45), Inches(2.55), Inches(1.15), RGBColor(23, 62, 126), RGBColor(59, 130, 246))
        _text(s, cx, Inches(4.58), Inches(2.55), Inches(0.5), big, size=26, bold=True, color=WHITE, align=PP_ALIGN.CENTER)
        _text(s, cx, Inches(5.12), Inches(2.55), Inches(0.35), sm, size=11, color=RGBColor(203, 213, 225), align=PP_ALIGN.CENTER)

    _text(s, Inches(0.85), Inches(6.05), Inches(11.5), Inches(0.45), "Prepared By: Intern / Data Analyst — Bluestock Fintech    |    June 2026    |    Individual Capstone (7 Days)", size=12.5, color=RGBColor(191, 219, 254))
    _text(s, Inches(0.85), Inches(6.88), Inches(11.6), Inches(0.4), "Public data from AMFI India, mfapi.in, NSE & BSE. Educational purposes only — not financial advice.", size=9.5, color=RGBColor(148, 163, 184))

    # ---------- SLIDE 2: PROBLEM & OBJECTIVE ----------
    s = prs.slides.add_slide(blank)
    _chrome(s, "Problem Statement & Project Objectives", "Context", 2)
    _card(s, Inches(0.55), Inches(1.22), Inches(6.0), Inches(5.5), CORAL)
    _text(s, Inches(0.82), Inches(1.42), Inches(5.4), Inches(0.4), "Five Core Industry Challenges (P1–P5)", size=16, bold=True, color=NAVY)
    _bullets(s, Inches(0.82), Inches(1.98), Inches(5.4), Inches(4.5), [
        "P1 — Data Fragmentation: NAV, AUM, SIP & holdings scattered across AMFI TXT, PDF & HTML tables.",
        "P2 — Comparison Gap: Raw NAVs lack Sharpe, Sortino, Alpha, Beta & drawdown context across AMCs.",
        "P3 — No Benchmark Tracking: Retail investors cannot easily track excess return vs NIFTY 50 / 100.",
        "P4 — Behaviour Blind Spot: Limited visibility into state, age & T30/B30 SIP ticket patterns.",
        "P5 — Slow Static Reporting: Monthly PDFs lag; stakeholders need live, self-service dashboards.",
    ], size=12.8, space_after=12)

    _card(s, Inches(6.8), Inches(1.22), Inches(5.98), Inches(5.5), TEAL)
    _text(s, Inches(7.07), Inches(1.42), Inches(5.4), Inches(0.4), "Eight Capstone Objectives Delivered (O1–O8)", size=16, bold=True, color=NAVY)
    _bullets(s, Inches(7.07), Inches(1.98), Inches(5.4), Inches(4.5), [
        "O1: Automated Python ETL pipeline from raw AMFI & API data.",
        "O2: Normalized SQLite star schema (11 tables, 12 indexes).",
        "O3: Deep EDA notebook with 17 publication-quality charts.",
        "O4: Mathematical performance & risk metrics + 0–100 scorecard.",
        "O5: 4-page interactive HTML dashboard + Power BI build pack.",
        "O6: Investor demographics, cohorts & SIP continuity analytics.",
        "O7: OLS Alpha/Beta & tracking error vs NIFTY 50 / NIFTY 100.",
        "O8: Final 18-page PDF report, 12-slide deck & clean GitHub repo.",
    ], size=12.5, space_after=8)

    # ---------- SLIDE 3: DATA SOURCES ----------
    s = prs.slides.add_slide(blank)
    _chrome(s, "Data Sources & Dataset Inventory", "Data", 3)
    sources = [
        ("AMFI India", "Daily NAV, Quarterly AUM, Folios", "amfiindia.com"),
        ("mfapi.in API", "6 Live NAV JSON Snapshots", "api.mfapi.in/mf/{code}"),
        ("NSE / BSE", "7 Benchmark Closing Indices", "nseindia.com / bseindia.com"),
    ]
    for i, (name, desc, url) in enumerate(sources):
        cx = Inches(0.55 + i * 4.18)
        _card(s, cx, Inches(1.22), Inches(3.92), Inches(1.28), [NAVY, BLUE, TEAL][i])
        _text(s, cx + Inches(0.18), Inches(1.4), Inches(3.55), Inches(0.35), name, size=15, bold=True, color=NAVY)
        _text(s, cx + Inches(0.18), Inches(1.78), Inches(3.55), Inches(0.3), desc, size=11.5, color=DARK)
        _text(s, cx + Inches(0.18), Inches(2.08), Inches(3.55), Inches(0.3), url, size=10, color=SLATE)

    tbl_shape = s.shapes.add_table(11, 4, Inches(0.55), Inches(2.75), Inches(12.23), Inches(3.95))
    t = tbl_shape.table
    headers = ["Dataset File", "Rows", "Period / Scope", "Key Analytics Role"]
    data_rows = [
        ("01_fund_master.csv", "40", "10 AMCs, Equity & Debt", "dim_fund metadata & expense ratios"),
        ("02_nav_history.csv", "46,000", "2022-01 to 2026-05 (1,150 bdays)", "CAGR, Sharpe, Sortino, VaR, Drawdowns"),
        ("03_aum_by_fund_house.csv", "90", "Semi-annual 2022–2025", "AMC market share (SBI ₹12.50L Cr)"),
        ("04_monthly_sip_inflows.csv", "48", "Jan 2022 – Dec 2025", "SIP peak ₹31,002 Cr & 9.35 Cr accts"),
        ("05_category_inflows.csv", "144", "FY 2024–25 (12 categories)", "Category heatmap & flow rankings"),
        ("06_industry_folio_count.csv", "21", "Jan 2022 – Dec 2025", "Folio surge 13.26 → 26.12 Cr"),
        ("07_scheme_performance.csv", "40", "Snapshot (19 cols)", "Reference checks & outlier flags"),
        ("08_investor_transactions.csv", "32,778", "5,000 investors (2024–2025)", "Cohorts, geo T30/B30 & SIP continuity"),
        ("09_portfolio_holdings.csv", "322", "34 Equity schemes (Dec 2025)", "Sector allocation & HHI concentration"),
        ("10_benchmark_indices.csv", "8,050", "7 indices × 1,150 bdays", "NIFTY 50/100 Alpha, Beta & TE"),
    ]
    widths = [Inches(3.2), Inches(1.2), Inches(3.2), Inches(4.63)]
    for c_idx, w in enumerate(widths):
        t.columns[c_idx].width = w
    for c_idx, h in enumerate(headers):
        cell = t.cell(0, c_idx)
        cell.fill.solid()
        cell.fill.fore_color.rgb = NAVY
        cell.text = h
        p = cell.text_frame.paragraphs[0]
        p.font.size = Pt(11)
        p.font.bold = True
        p.font.color.rgb = WHITE
    for r_idx, row in enumerate(data_rows, start=1):
        for c_idx, val in enumerate(row):
            cell = t.cell(r_idx, c_idx)
            cell.fill.solid()
            cell.fill.fore_color.rgb = WHITE if r_idx % 2 else RGBColor(241, 245, 249)
            cell.text = val
            p = cell.text_frame.paragraphs[0]
            p.font.size = Pt(10.2)
            p.font.color.rgb = DARK

    # ---------- SLIDE 4: ARCHITECTURE ----------
    s = prs.slides.add_slide(blank)
    _chrome(s, "System Architecture & ETL Pipeline", "Architecture", 4)
    layers = [
        ("1. EXTRACT", NAVY, "10 CSV Datasets + mfapi.in Live REST API (6 schemes)  →  Immutable data/raw/"),
        ("2. TRANSFORM", BLUE, "data_cleaning.py: ISO Dates, TEXT amfi_code, Dedup, Ffill Safeguard, Range & FK Checks"),
        ("3. LOAD", RGBColor(2, 132, 199), "load_database.py (SQLAlchemy) → 11-Table SQLite Star Schema (11.69 MB, 0 FK errors)"),
        ("4. ANALYSE", TEAL, "EDA (17 Charts)  •  Performance/Scorecard (Day 4)  •  VaR, Cohorts, SIP, HHI, Recommender (Day 6)"),
        ("5. VISUALISE", NAVY, "4-Page Offline HTML Dashboard  •  Dashboard.pdf + PNGs  •  Power BI Theme & Data Pack"),
    ]
    for i, (lbl, col, desc) in enumerate(layers):
        ly = Inches(1.22 + i * 0.98)
        _rect(s, Inches(0.65), ly, Inches(2.2), Inches(0.72), col)
        _text(s, Inches(0.65), ly, Inches(2.2), Inches(0.72), lbl, size=13, bold=True, color=WHITE, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)
        _rect(s, Inches(2.90), ly, Inches(9.78), Inches(0.72), WHITE, RGBColor(203, 213, 225))
        _text(s, Inches(3.15), ly, Inches(9.35), Inches(0.72), desc, size=12.5, color=DARK, valign=MSO_ANCHOR.MIDDLE)

    _card(s, Inches(0.65), Inches(6.18), Inches(12.03), Inches(0.72), AMBER)
    _text(s, Inches(0.9), Inches(6.27), Inches(11.5), Inches(0.55), "Single Command Master Runner:  python run_pipeline.py   |   Stack: Python • Pandas • SQLite • SQLAlchemy • SciPy • Matplotlib • Seaborn • Plotly • Power BI", size=12.2, bold=True, color=NAVY, valign=MSO_ANCHOR.MIDDLE)

    # ---------- SLIDE 5: EDA HIGHLIGHTS I ----------
    s = prs.slides.add_slide(blank)
    _chrome(s, "EDA Highlights I — AMC AUM & SIP Growth", "EDA", 5)
    _card(s, Inches(0.55), Inches(1.2), Inches(6.0), Inches(4.55), NAVY)
    _pic_fit(s, EDA_DIR / "03_aum_growth_by_amc.png", Inches(0.65), Inches(1.32), Inches(5.8), Inches(4.3))
    _card(s, Inches(6.78), Inches(1.2), Inches(6.0), Inches(4.55), TEAL)
    _pic_fit(s, EDA_DIR / "05_sip_inflow_trend.png", Inches(6.88), Inches(1.32), Inches(5.8), Inches(4.3))
    _card(s, Inches(0.55), Inches(5.92), Inches(12.23), Inches(0.95), BLUE)
    _text(s, Inches(0.8), Inches(6.07), Inches(11.7), Inches(0.7),
          "•  SBI Mutual Fund leads Dec 2025 AUM at ₹12.50L Cr — Top 3 AMCs (SBI, ICICI Pru, HDFC) hold 51.9% of Top-10 AUM.\n"
          "•  Monthly SIP inflows surged +169.2% from ₹11,517 Cr (Jan 2022) to a record ₹31,002 Cr (Dec 2025) across 9.35 Cr active accounts.",
          size=12.5, bold=False, color=DARK, valign=MSO_ANCHOR.MIDDLE)

    # ---------- SLIDE 6: EDA HIGHLIGHTS II ----------
    s = prs.slides.add_slide(blank)
    _chrome(s, "EDA Highlights II — Folios, Sectors & Demographics", "EDA", 6)
    _card(s, Inches(0.55), Inches(1.2), Inches(6.25), Inches(4.55), BLUE)
    _pic_fit(s, EDA_DIR / "14_folio_count_growth.png", Inches(0.65), Inches(1.32), Inches(6.05), Inches(4.3))
    _card(s, Inches(7.02), Inches(1.2), Inches(5.76), Inches(4.55), AMBER)
    _pic_fit(s, EDA_DIR / "16_sector_allocation_donut.png", Inches(7.12), Inches(1.32), Inches(5.56), Inches(4.3))
    _card(s, Inches(0.55), Inches(5.92), Inches(12.23), Inches(0.95), TEAL)
    _text(s, Inches(0.8), Inches(6.07), Inches(11.7), Inches(0.7),
          "•  Total folios nearly doubled: 13.26 Cr (Jan 2022) → 26.12 Cr (Dec 2025), led by Equity folios climbing from 9.28 Cr to 18.28 Cr.\n"
          "•  Age 26–35 represents 40.7% of investors | T30 holds 65.9% value (B30: 34.1%) | Banking dominates equity holdings (19.3%).",
          size=12.5, color=DARK, valign=MSO_ANCHOR.MIDDLE)

    # ---------- SLIDE 7: PERFORMANCE METRICS I ----------
    s = prs.slides.add_slide(blank)
    _chrome(s, "Performance Metrics I — Benchmarks & Scorecard", "Performance", 7)
    _card(s, Inches(0.55), Inches(1.2), Inches(6.0), Inches(4.55), NAVY)
    _pic_fit(s, PERF_DIR / "benchmark_chart.png", Inches(0.65), Inches(1.32), Inches(5.8), Inches(4.3))
    _card(s, Inches(6.78), Inches(1.2), Inches(6.0), Inches(4.55), TEAL)
    _pic_fit(s, PERF_DIR / "05_fund_scorecard_top15.png", Inches(6.88), Inches(1.32), Inches(5.8), Inches(4.3))
    top1 = sc.iloc[0]
    _card(s, Inches(0.55), Inches(5.92), Inches(12.23), Inches(0.95), BLUE)
    _text(s, Inches(0.8), Inches(6.07), Inches(11.7), Inches(0.7),
          f"•  #1 Ranked Scheme: {top1['scheme_name'].split(' - ')[0]} (R) — Score {top1['composite_score']:.2f}/100 (3Y CAGR {top1['cagr_3yr_pct']:.2f}%, Sharpe {top1['sharpe_ratio']:.3f}, Max DD {top1['max_drawdown_pct']:.2f}%).\n"
          "•  Composite Model: 30% 3Y CAGR + 25% Sharpe (Rf=6.5%) + 20% Alpha + 15% Expense Ratio (inv) + 10% Max Drawdown (inv).",
          size=12.2, color=DARK, valign=MSO_ANCHOR.MIDDLE)

    # ---------- SLIDE 8: PERFORMANCE METRICS II ----------
    s = prs.slides.add_slide(blank)
    _chrome(s, "Performance Metrics II — Tail Risk, HHI & Recommender", "Risk Analytics", 8)
    _card(s, Inches(0.55), Inches(1.2), Inches(6.0), Inches(4.25), CORAL)
    _pic_fit(s, ADV_DIR / "var_cvar_chart.png", Inches(0.65), Inches(1.32), Inches(5.8), Inches(4.0))
    _card(s, Inches(6.78), Inches(1.2), Inches(6.0), Inches(4.25), AMBER)
    _pic_fit(s, ADV_DIR / "sector_hhi_chart.png", Inches(6.88), Inches(1.32), Inches(5.8), Inches(4.0))

    rec_cards = [
        ("LOW RISK PICKS (recommender.py)", TEAL, "1. ICICI Pru Liquid (R) • Sharpe 0.496\n2. Kotak Liquid (R) • Sharpe -0.089"),
        ("MODERATE RISK PICKS", BLUE, "1. Mirae Asset Large Cap (R) • Sharpe 1.448\n2. Kotak Flexicap (R) • Sharpe 1.307"),
        ("HIGH RISK PICKS", NAVY, "1. Mirae Asset Tax Saver (R) • Sharpe 1.235\n2. ICICI Pru Midcap (R) • Sharpe 1.180"),
    ]
    for i, (lbl, col, body) in enumerate(rec_cards):
        cx = Inches(0.55 + i * 4.18)
        _card(s, cx, Inches(5.65), Inches(3.92), Inches(1.22), col)
        _text(s, cx + Inches(0.16), Inches(5.78), Inches(3.6), Inches(0.32), lbl, size=10, bold=True, color=col)
        _text(s, cx + Inches(0.16), Inches(6.12), Inches(3.6), Inches(0.65), body, size=10.5, color=DARK)

    # ---------- SLIDE 9: DASHBOARD I ----------
    s = prs.slides.add_slide(blank)
    _chrome(s, "Dashboard Showcase I — Overview & Performance", "Dashboard", 9)
    _card(s, Inches(0.55), Inches(1.25), Inches(6.02), Inches(4.85), NAVY)
    _pic_fit(s, DASH_DIR / "page1_industry_overview.png", Inches(0.63), Inches(1.38), Inches(5.86), Inches(4.58))
    _card(s, Inches(6.76), Inches(1.25), Inches(6.02), Inches(4.85), BLUE)
    _pic_fit(s, DASH_DIR / "page2_fund_performance.png", Inches(6.84), Inches(1.38), Inches(5.86), Inches(4.58))
    _text(s, Inches(0.55), Inches(6.28), Inches(12.23), Inches(0.55), "Live offline HTML version: dashboard/bluestock_mf_dashboard.html (dynamic slicers + fund vs benchmark + sortable scorecard) | Power BI .pbix included in dashboard/powerbi/data/.", size=11.2, bold=True, color=NAVY, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)

    # ---------- SLIDE 10: DASHBOARD II ----------
    s = prs.slides.add_slide(blank)
    _chrome(s, "Dashboard Showcase II — Investor & Market Trends", "Dashboard", 10)
    _card(s, Inches(0.55), Inches(1.25), Inches(6.02), Inches(4.85), TEAL)
    _pic_fit(s, DASH_DIR / "page3_investor_analytics.png", Inches(0.63), Inches(1.38), Inches(5.86), Inches(4.58))
    _card(s, Inches(6.76), Inches(1.25), Inches(6.02), Inches(4.85), AMBER)
    _pic_fit(s, DASH_DIR / "page4_sip_market_trends.png", Inches(6.84), Inches(1.38), Inches(5.86), Inches(4.58))
    _text(s, Inches(0.55), Inches(6.28), Inches(12.23), Inches(0.55), "Executive 4-page export: dashboard/Dashboard.pdf  |  Power BI Theme & 12 clean CSVs ready in dashboard/powerbi/.", size=11.5, bold=True, color=NAVY, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)

    # ---------- SLIDE 11: KEY FINDINGS & LIMITATIONS ----------
    s = prs.slides.add_slide(blank)
    _chrome(s, "Key Findings, Recommendations & Limitations", "Summary", 11)
    _card(s, Inches(0.55), Inches(1.22), Inches(6.0), Inches(5.5), TEAL)
    _text(s, Inches(0.82), Inches(1.42), Inches(5.4), Inches(0.4), "Actionable Recommendations", size=16, bold=True, color=NAVY)
    _bullets(s, Inches(0.82), Inches(1.98), Inches(5.4), Inches(4.5), [
        "Choose Direct plans to save ~0.57% pts/yr in average expense ratio vs Regular plans.",
        "Balance Small Cap volatility (-52.6% Max DD, -2.69% daily 95% VaR) with Large Cap or Debt.",
        "Target B30 digital onboarding (34.1% of transaction value) using UPI autopay & regional UX.",
        "Trigger automated SIP nudges when average debit gaps exceed 35 days.",
        "Monitor equity funds with HHI > 2,500 (4 of 34 schemes) during quarterly reviews.",
        "Next step: Automate daily mfapi.in ETL & publish the Power BI .pbix to Power BI Service.",
    ], size=12.4, space_after=10)

    _card(s, Inches(6.8), Inches(1.22), Inches(5.98), Inches(5.5), CORAL)
    _text(s, Inches(7.07), Inches(1.42), Inches(5.4), Inches(0.4), "Transparent Data Limitations", size=16, bold=True, color=NAVY)
    _bullets(s, Inches(7.07), Inches(1.98), Inches(5.4), Inches(4.5), [
        "5 of 6 mfapi.in AMFI codes listed in the PDF map to different live schemes (kept isolated in data/raw/).",
        "Daily NAV & benchmark series are independently simulated (r ≈ -0.09..0.07, OLS Beta ≈ 0).",
        "NAV history spans ~4.56 years, so 5Y NAV-based CAGR is reported as NaN alongside snapshot 5Y.",
        "NAV-computed vs provided 3Y CAGR diverges by 9.20% pts mean |diff| (r = 0.108).",
        "Synthetic transaction dates are randomly spaced, inflating >35d SIP gap flags (97.8%).",
        "3 Liquid funds flagged HIGH_OUTLIER Sharpe (>3.0) in the provided snapshot.",
    ], size=12.1, space_after=9)

    # ---------- SLIDE 12: THANK YOU ----------
    s = prs.slides.add_slide(blank)
    _bg(s, NAVY)
    _rect(s, Inches(0), Inches(0.0), SLIDE_W, Inches(0.10), TEAL)
    _text(s, Inches(0.85), Inches(2.05), Inches(11.6), Inches(1.1), "Thank You!", size=48, bold=True, color=WHITE, align=PP_ALIGN.CENTER)
    _text(s, Inches(0.85), Inches(3.2), Inches(11.6), Inches(0.6), "Questions & Discussion  |  Bluestock Fintech Mutual Fund Analytics Capstone", size=19, color=RGBColor(147, 197, 253), align=PP_ALIGN.CENTER)
    _rect(s, Inches(4.15), Inches(4.05), Inches(5.03), Inches(0.04), TEAL)
    _text(s, Inches(0.85), Inches(4.35), Inches(11.6), Inches(0.8),
          "GitHub Repository: https://github.com/EktaTiwari21/bluestock-mf-capstone\n"
          "Run Everything:  python run_pipeline.py   |   Dashboard: dashboard/bluestock_mf_dashboard.html",
          size=13.5, color=RGBColor(226, 232, 240), align=PP_ALIGN.CENTER)
    _text(s, Inches(1.2), Inches(6.0), Inches(10.9), Inches(0.8),
          "Disclaimer: All data in this project is sourced from publicly available information published by AMFI India, NSE, BSE "
          "and open APIs (mfapi.in). This project is for educational purposes only and does not constitute financial advice. "
          "Mutual Fund investments are subject to market risks.",
          size=10, color=RGBColor(148, 163, 184), align=PP_ALIGN.CENTER)

    OUT_PPTX.parent.mkdir(parents=True, exist_ok=True)
    prs.save(OUT_PPTX)
    size_mb = OUT_PPTX.stat().st_size / (1024 * 1024)
    print(f"Generated {len(prs.slides)}-slide presentation: {OUT_PPTX} ({size_mb:.2f} MB)")


if __name__ == "__main__":
    build_deck()
