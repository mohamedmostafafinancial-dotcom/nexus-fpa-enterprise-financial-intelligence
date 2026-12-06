#!/usr/bin/env python3
"""NEXUS FP&A - executive PDF reports (19, 21) and board deck (20)."""
import csv, os, sqlite3
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
from reportlab.lib import colors

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R = os.path.join(BASE, "reports")
styles = getSampleStyleSheet()

def tbl(data):
    t = Table(data)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1f3864")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("GRID", (0, 0), (-1, -1), 0.25, colors.grey),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#eef2f8")]),
    ]))
    return t

def P(text, style="BodyText"):
    return Paragraph(text, styles[style])

DISCLAIMER = ("Independent analysis by Mohamed Mostafa Financial Consulting based solely on Almarai Company's "
              "published public data. No engagement, mandate or relationship with Almarai exists or is claimed. "
              "Classifications: ACTUAL = published figure; DERIVED = computed from actuals; FORECAST/ASSUMPTION = "
              "forward-looking analyst estimates with documented basis; UNAVAILABLE = not published.")

an = list(csv.DictReader(open(os.path.join(BASE, "data", "analysis.csv"))))
def metric(name, period):
    for r in an:
        if r["name"] == name and r["period"] == period:
            return r["value"]
    return "n/a"

def pnl_row(name, period):
    con = sqlite3.connect(os.path.join(BASE, "data", "nexus_fpa.db"))
    v = con.execute("SELECT SUM(value_sar_000) FROM figures_resolved WHERE statement='IS' AND account_canonical=? AND period=? AND part='P&L'",
                    (name, period)).fetchone()[0]
    con.close()
    return v

YEARS = ["FY2021", "FY2022", "FY2023", "FY2024", "FY2025"]
def fmt(v):
    return f"{v:,.0f}" if isinstance(v, (int, float)) else str(v)

def build_pdf(path, title, sections):
    doc = SimpleDocTemplate(path, pagesize=A4, leftMargin=1.8*cm, rightMargin=1.8*cm)
    story = [P(title, "Title"), Spacer(1, 0.3*cm), P(DISCLAIMER, "Italic"), Spacer(1, 0.4*cm)]
    for head, body in sections:
        story.append(P(head, "Heading2"))
        story.extend(body)
        story.append(Spacer(1, 0.3*cm))
    doc.build(story)
    print("wrote", os.path.basename(path))

# ---------- 19 EXECUTIVE MANAGEMENT REPORT ----------
pnl = [["SAR '000"] + YEARS]
for label, canon in (("Revenue", "revenue"), ("Gross profit", "gross_profit"),
                     ("Operating profit", "operating_profit"), ("Net income", "profit_for_year")):
    pnl.append([label] + [fmt(pnl_row(canon, y)) for y in YEARS])
kpis = [["KPI", "FY2023", "FY2024", "FY2025", "Reading"]]
for k, reading in (("Gross margin", "broadly stable, mild erosion"), ("EBITDA margin", "stable ~25%"),
                   ("ROE", "easing as equity builds"), ("Net debt / EBITDA", "rising - watch"),
                   ("Cash conversion cycle", "long, inventory-driven"), ("Interest coverage", "comfortable")):
    kpis.append([k, metric(k, "FY2023"), metric(k, "FY2024"), metric(k, "FY2025"), reading])
build_pdf(os.path.join(R, "19_EXECUTIVE_MANAGEMENT_REPORT.pdf"),
    "NEXUS FP&A - Executive Management Report: Almarai Company (Tadawul 2280)",
    [("1. Situation", [P("Almarai is the region's largest integrated food and dairy platform. Revenue grew from SAR 15.85bn (FY2021) to SAR 22.06bn (FY2025), an 8.6% CAGR, with net income rising from SAR 1.58bn to SAR 2.46bn. Growth accelerated to +9.7% YoY in 9M-2026 (ACTUAL, interim).")]),
     ("2. Historical P&L (ACTUAL, published)", [tbl(pnl)]),
     ("3. Key indicators (DERIVED)", [tbl(kpis)]),
     ("4. What the numbers say", [P("- Profitability is stable: gross margin 31-32%, EBITDA margin ~25% across five years.<br/>- The investment program peaked in FY2025: capex ~SAR 5.4bn absorbed nearly all operating cash flow; FCF ~SAR 36m.<br/>- Net debt reached SAR 12.5bn (2.25x EBITDA) and 9M-2026 shows continued heavy debt rollover (SAR 14.7bn repaid vs SAR 16.2bn drawn).<br/>- Working capital is the cash lever: DIO ~141 days; CCC ~81 days.<br/>- Segment mix: Dairy & Juice 66% of revenue; Other Activities loss narrowed to SAR -23m (from -65m).<br/>- Egypt/Jordan: recurring FX translation losses and a 25% overdraft rate in Egypt.")]),
     ("5. Priorities (from the transformation plan)", [P("1) Release working capital (10 days DIO = ~SAR 383m cash, ESTIMATE). 2) Stage-gate the capex program back toward ~SAR 3.5bn p.a. to restore FCF. 3) Term-out short-term debt; hold Net debt/EBITDA under 2.5x. 4) Fix Egypt funding cost. 5) Scale-or-exit reviews for loss-making new categories. Expected impacts are ESTIMATES with documented bases (see 18_FINANCIAL_TRANSFORMATION_PLAN.xlsx), not achieved savings.")]),
     ("6. Data honesty", [P("Not published and therefore not shown as fact: monthly data, price/volume/mix split, cost-by-nature detail, customer concentration, debt covenants, project-level returns. Each is marked UNAVAILABLE in the working files.")])])

# ---------- 21 FINAL FINANCIAL ADVISORY REPORT ----------
build_pdf(os.path.join(R, "21_FINAL_FINANCIAL_ADVISORY_REPORT.pdf"),
    "NEXUS FP&A - Final Financial Advisory Report: Almarai Company (Tadawul 2280)",
    [("1. Engagement scope and method", [P("Full FP&A cycle over published data: 5-year historical database (721 resolved figures, 436 verified across two sources), validation engine (50/50 equation checks passed; 21 restatement cells documented), ratio suite, segment and geographic analysis, driver-based 3-year model, 5 scenarios, draft budget, rolling forecast, 13-week cash forecast, risk register and transformation plan.")]),
     ("2. Financial position", [P("FY2025: revenue SAR 22.06bn (+5.2%), net income SAR 2.46bn (+6.2%), total assets SAR 39.97bn, equity SAR 20.53bn, net debt SAR 12.52bn. 9M-2026: revenue SAR 18.22bn (+9.7%), net income SAR 1.99bn (flat), CFO SAR 3.48bn (vs SAR 3.86bn).")]),
     ("3. Advisory conclusions", [P("Almarai's earnings quality is high (stable margins, strong brands, vertical integration). The financial story of FY2025-2026 is capex absorption: the growth program is consuming free cash flow and is funded with short-tenor debt. The advisory agenda is therefore capital phasing and funding structure, not profitability repair. Every recommendation in the action plan carries its evidence base and an ESTIMATE classification.")]),
     ("4. Scenario envelope (FORECAST)", [P("Base FY2026: revenue ~SAR 24.2bn, net income ~SAR 2.72bn. Stress case (revenue -8%, margin -2pp, DSO +10d) keeps the company profitable but pushes cash negative without funding action - reinforcing the term-out recommendation. Scenario assumptions are documented in 13_SCENARIO_ANALYSIS.xlsx.")]),
     ("5. Limitations", [P("No access to internal data: budgets, cost centers, monthly closes, covenant terms, project pipelines. All forward content is analyst FORECAST/ASSUMPTION, not company guidance. OCR was not used; image-only interim pages were read and every transcribed figure was tie-out verified (A=L+E, cash walk).")]),
     ("6. Deliverables index", [P("01-21 files per the project charter: source register, historical database, validation, analyses, model, budget, forecast, scenarios, capex, debt, KPI, risk, transformation, executive reports and board deck. Plus the NEXUS FP&A software platform (app/) serving this database via API.")])])

# ---------- 20 BOARD PRESENTATION ----------
from pptx import Presentation
from pptx.util import Inches, Pt
prs = Presentation()
def slide(title, bullets):
    s = prs.slides.add_slide(prs.slide_layouts[1])
    s.shapes.title.text = title
    tf = s.placeholders[1].text_frame
    tf.text = bullets[0]
    for b in bullets[1:]:
        tf.add_paragraph().text = b
slides = [
 ("NEXUS FP&A - Board Financial Presentation", ["Almarai Company (Tadawul 2280) - independent analysis of published data", "Mohamed Mostafa Financial Consulting - December 2026"]),
 ("Executive summary", ["Five-year revenue CAGR 8.6% to SAR 22.1bn; net income SAR 2.46bn FY2025", "9M-2026 revenue +9.7% YoY (ACTUAL interim)", "Capex peak absorbed FY2025 free cash flow; net debt SAR 12.5bn (2.25x EBITDA)", "Agenda: capital phasing, funding structure, working-capital release"]),
 ("Historical performance", ["Revenue: 15.85 / 18.72 / 19.58 / 20.98 / 22.06 SAR bn (FY21-25)", "Net income: 1.58 / 1.78 / 2.05 / 2.31 / 2.46 SAR bn", "Gross margin stable 31-32%; EBITDA margin ~25% (DERIVED)"]),
 ("Revenue trends", ["Dairy & Juice 66% of third-party revenue (FY2025 ACTUAL segment note)", "Saudi Arabia 66%, Other GCC 21%, Other 13% of revenue", "Other Activities +17% revenue in FY2025; loss narrowed to SAR -23m"]),
 ("Profitability", ["ROE 12.5%, ROIC 9.3%, ROCE 9.1% (FY2025, DERIVED)", "Net margin ~11% held across the period"]),
 ("Cost structure", ["Cost of sales ~69% of revenue; S&D ratio improved 15.9% to 14.6% (FY21-25)", "By-nature cost split not published - marked UNAVAILABLE, not estimated"]),
 ("Working capital", ["CCC ~81 days; DIO ~141 days; DSO ~42 days; DPO ~102 days", "10 days DIO = ~SAR 383m cash (ESTIMATE, basis stated)"]),
 ("Cash flow", ["CFO: 4.9 / 3.8 / 4.5 / 6.0 / 5.5 SAR bn (FY21-25)", "FY2025 FCF ~SAR 36m after SAR 5.4bn capex; 9M-2026 FCF ~SAR -30m"]),
 ("Liquidity", ["Current ratio 1.47x; operating cash flow ratio 0.85x (FY2025)", "Cash SAR 523m at FY2025; SAR 548m at Sep-2026"]),
 ("Debt & financing", ["Net debt SAR 12.5bn, 2.25x EBITDA, interest cover 6.6x (FY2025)", "9M-2026: SAR 14.7bn repayments vs SAR 16.2bn proceeds - heavy rollover", "Egypt overdraft at 25.0% (Note 34)"]),
 ("Financial risks", ["Top: funding/rollover, EGP translation, inventory-heavy CCC, margin drift", "Full register: 17_FINANCIAL_RISK_REGISTER.xlsx"]),
 ("Budget & forecast", ["Base FY2026: revenue ~SAR 24.2bn, NI ~SAR 2.72bn (FORECAST, run-rate)", "FY2027-28 growth assumption 7%/6%; capex normalized to SAR 3.5bn", "Draft budget is UNAPPROVED - independent analysis"]),
 ("Scenarios", ["Optimistic / Pessimistic / Stress envelopes documented", "Stress: profitable but cash-negative without funding action"]),
 ("Strategic opportunities", ["Working-capital release, funding term-out, Egypt funding fix, new-category stage gates"]),
 ("Financial improvement plan", ["6 actions with owners, deadlines and ESTIMATE-classified impacts (file 18)"]),
 ("Expected financial impact", ["~SAR 600m+ cash release potential (WC), FCF restored to ~SAR 1-1.5bn at normalized capex (ESTIMATES)"]),
 ("Implementation roadmap", ["0-6m: collections, inventory program, funding term-out design", "6-18m: capex stage gates, Egypt funding, category reviews", "Monthly tracking cadence defined in file 18"]),
 ("Data integrity statement", ["Every figure traces to a published source (figures_raw register)", "50/50 balance and cash-flow checks passed; 21 restatements disclosed", "No invented data: gaps are marked UNAVAILABLE"]),
]
for t, b in slides:
    slide(t, b)
prs.save(os.path.join(R, "20_BOARD_PRESENTATION.pptx"))
print("wrote 20_BOARD_PRESENTATION.pptx")
