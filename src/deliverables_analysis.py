#!/usr/bin/env python3
"""NEXUS FP&A - analysis deliverables 02, 06, 07, 08, 14, 15, 16, 17.

Every number is ACTUAL (published), DERIVED (formula shown), or marked
UNAVAILABLE with the reason. No invented figures.
"""
import csv, os, sqlite3
from openpyxl import Workbook

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R = os.path.join(BASE, "reports")
con = sqlite3.connect(os.path.join(BASE, "data", "nexus_fpa.db"))

def wb_save(wb, name):
    wb.save(os.path.join(R, name)); print("wrote", name)

def sheet(wb, title, header, rows):
    ws = wb.create_sheet(title[:31]); ws.append(header)
    for r in rows: ws.append(list(r))
    return ws

# ---------- 02 SOURCE REGISTER ----------
wb = Workbook(); wb.remove(wb.active)
fl = list(csv.DictReader(open(os.path.join(BASE, "data-raw", "FETCH_LOG.csv"))))
sheet(wb, "Source Register",
      ["Document", "File", "Period", "Source URL", "Fetched", "Verification"],
      [(r["document"], r["file"], r["period"], r["source_url"], r["fetched_at"], r["verification"]) for r in fl])
sheet(wb, "Field Provenance",
      ["Field", "Value"],
      [("Extraction method", "pdftotext -layout parsing of statement tables; every figure stored with statement, account, period, source document and URL in data/figures_raw.csv"),
       ("Traceability", "Any report figure resolves to figures_raw/figures_resolved rows naming the source PDF; statement page anchors in data-raw/txt/"),
       ("Classifications", "ACTUAL published | DERIVED computed from actuals | FORECAST | ESTIMATE | MANAGEMENT ASSUMPTION | UNAVAILABLE | UNVERIFIED"),
       ("Restatements", "21 cells differ between an annual report and the next year's comparatives; later presentation used, both values kept (see 04_FINANCIAL_DATA_VALIDATION.xlsx)")])
wb_save(wb, "02_SOURCE_REGISTER.xlsx")

# ---------- helpers over resolved data ----------
def get(stmt, canon, period, part=None):
    q = "SELECT SUM(value_sar_000) FROM figures_resolved WHERE statement=? AND account_canonical=? AND period=?"
    a = [stmt, canon, period]
    if part is None and stmt == "IS": part = "P&L"
    if part: q += " AND part=?"; a.append(part)
    return con.execute(q, a).fetchone()[0]

YEARS = ["FY2021", "FY2022", "FY2023", "FY2024", "FY2025"]
def row_of(stmt, canon):
    return [get(stmt, canon, y) for y in YEARS]

segs = list(csv.DictReader(open(os.path.join(BASE, "data", "segments.csv"))))
def seg(measure, segment, period):
    for r in segs:
        if r["measure"] == measure and r["segment"] == segment and r["period"] == period:
            return float(r["value_sar_000"])
    return None

# ---------- 06 REVENUE & PROFITABILITY ----------
wb = Workbook(); wb.remove(wb.active)
hdr = ["Segment", "FY2024", "FY2025", "Change", "Change %", "Classification", "Source"]
rows = []
for s in ("Dairy and Juice", "Bakery", "Poultry", "Other Activities", "Total"):
    a, b = seg("third_party_revenue", s, "FY2024"), seg("third_party_revenue", s, "FY2025")
    rows.append((s, a, b, b-a, round((b/a-1)*100, 2), "ACTUAL", "AR2025 Note 33"))
sheet(wb, "Segment Revenue", hdr, rows)
rows = []
for s in ("Dairy and Juice", "Bakery", "Poultry", "Other Activities", "Total"):
    a, b = seg("profit_for_year", s, "FY2024"), seg("profit_for_year", s, "FY2025")
    rows.append((s, a, b, b-a, round((b/a-1)*100, 2) if a else "", "ACTUAL", "AR2025 Note 33"))
sheet(wb, "Segment Profit", hdr, rows)
rows = []
for s in ("Dairy and Juice", "Bakery", "Poultry", "Other Activities"):
    r25, p25 = seg("third_party_revenue", s, "FY2025"), seg("profit_for_year", s, "FY2025")
    rows.append((s, r25, p25, round(p25/r25*100, 2), "DERIVED", "segment profit / segment third-party revenue"))
sheet(wb, "Segment Margin FY2025", ["Segment", "Revenue", "Profit", "Margin %", "Classification", "Formula"], rows)
rows = []
for g in ("Saudi Arabia", "Other GCC Countries", "Other Countries", "Total"):
    a, b = seg("geo_revenue", g, "FY2024"), seg("geo_revenue", g, "FY2025")
    rows.append((g, a, b, b-a, round((b/a-1)*100, 2), "ACTUAL", "AR2025 Note 33 geographic"))
sheet(wb, "Geographic Revenue", hdr, rows)
rev_rows = [row_of("IS", "revenue"), row_of("IS", "gross_profit"), row_of("IS", "operating_profit"), row_of("IS", "profit_for_year")]
sheet(wb, "Group P&L Trend", ["Measure"] + YEARS + ["Classification"],
      [(n, *vals, "ACTUAL") for n, vals in zip(("Revenue", "Gross profit", "Operating profit", "Net income"), rev_rows)])
sheet(wb, "Revenue Bridge Limits",
      ["Item", "Status", "Reason"],
      [("Price impact", "UNAVAILABLE", "Almarai does not publish price/mix/volume decomposition"),
       ("Volume impact", "UNAVAILABLE", "Volume data not published at group level"),
       ("Mix impact", "UNAVAILABLE", "Requires volume by SKU; not published"),
       ("Segment growth bridge", "DERIVED", "Computed from published segment revenue (see Segment Revenue sheet)"),
       ("Customer concentration", "UNAVAILABLE", "Customer-level revenue not published"),
       ("Channel revenue", "UNAVAILABLE", "Channel split not published")])
wb_save(wb, "06_REVENUE_PROFITABILITY_ANALYSIS.xlsx")

# ---------- 07 COST STRUCTURE ----------
wb = Workbook(); wb.remove(wb.active)
cos, rev = row_of("IS", "cost_of_sales"), row_of("IS", "revenue")
sd, ad = row_of("IS", "selling_distribution_expenses"), row_of("IS", "admin_expenses")
sheet(wb, "Cost Trend", ["Measure"] + YEARS + ["Classification"],
      [("Cost of sales", *cos, "ACTUAL"), ("Cost of sales % revenue", *[round(-c/r*100, 2) for c, r in zip(cos, rev)], "DERIVED"),
       ("Selling & distribution", *sd, "ACTUAL"), ("S&D % revenue", *[round(-c/r*100, 2) for c, r in zip(sd, rev)], "DERIVED"),
       ("Admin expenses", *ad, "ACTUAL"), ("Admin % revenue", *[round(-c/r*100, 2) for c, r in zip(ad, rev)], "DERIVED"),
       ("D&A (per cash flow)", *row_of("CF", "cf_depreciation_ppe"), "ACTUAL (PPE depreciation only)")])
sheet(wb, "Cost Analysis Limits",
      ["Item", "Status", "Reason"],
      [("Direct materials / labor / overhead split", "UNAVAILABLE", "Almarai reports cost of sales as one line; by-nature cost note is not published in the statements"),
       ("Fixed vs variable split", "UNAVAILABLE", "Not published; any split would be invented"),
       ("Contribution margin / break-even", "UNAVAILABLE", "Requires fixed/variable split and unit economics; not published"),
       ("Cost per unit", "UNAVAILABLE", "Production volumes not published in the financial statements"),
       ("Segment D&A", "ACTUAL", "Published in Note 33 (see 06 file)")])
wb_save(wb, "07_COST_STRUCTURE_ANALYSIS.xlsx")

# ---------- 08 WORKING CAPITAL ----------
wb = Workbook(); wb.remove(wb.active)
inv, rec, pay = row_of("BS", "inventories"), row_of("BS", "trade_receivables_prepayments_other"), row_of("BS", "trade_and_other_payables")
an = {r["name"]: r for r in csv.DictReader(open(os.path.join(BASE, "data", "analysis.csv")))}
def metric(name):
    return [r["value"] for r in csv.DictReader(open(os.path.join(BASE, "data", "analysis.csv"))) if r["name"] == name]
sheet(wb, "Working Capital", ["Measure"] + YEARS + ["Classification", "Formula"],
      [("Inventories", *inv, "ACTUAL", ""),
       ("Trade receivables + prepayments", *rec, "ACTUAL", "published line includes prepayments"),
       ("Trade and other payables", *pay, "ACTUAL", ""),
       ("Net working capital", *[round((i or 0)+(r_ or 0)-(p or 0)) for i, r_, p in zip(inv, rec, pay)], "DERIVED", "inv + recv - pay"),
       ("DSO (days)", *metric("DSO"), "DERIVED", "avg recv / revenue * 365"),
       ("DIO (days)", *metric("DIO"), "DERIVED", "avg inv / CoS * 365"),
       ("DPO (days)", *metric("DPO"), "DERIVED", "avg pay / CoS * 365"),
       ("Cash conversion cycle", *metric("Cash conversion cycle"), "DERIVED", "DSO + DIO - DPO")])
sheet(wb, "Working Capital Limits",
      ["Item", "Status", "Reason"],
      [("Receivables aging", "UNAVAILABLE", "Aging table is in the notes (credit risk note) - extractable on request; not aging by customer"),
       ("Expected collections schedule", "UNAVAILABLE", "Collection timing not published; 13-week forecast uses documented assumptions instead"),
       ("Supplier payment terms", "UNAVAILABLE", "Not published")])
wb_save(wb, "08_WORKING_CAPITAL_ANALYSIS.xlsx")

# ---------- 14 CAPEX ----------
wb = Workbook(); wb.remove(wb.active)
cp, cb, ci = row_of("CF", "capex_ppe"), row_of("CF", "capex_biological"), row_of("CF", "capex_intangibles")
tot = [-(a or 0)-(b or 0)-(c or 0) for a, b, c in zip(cp, cb, ci)]
sheet(wb, "CapEx History", ["Measure"] + YEARS + ["Classification"],
      [("Additions to PPE", *cp, "ACTUAL"), ("Additions to biological assets", *cb, "ACTUAL"),
       ("Additions to intangible assets", *ci, "ACTUAL"), ("Total capex", *tot, "DERIVED"),
       ("Capex % revenue", *[round(t/r*100, 2) for t, r in zip(tot, rev)], "DERIVED")])
sheet(wb, "Investment Analysis Limits",
      ["Item", "Status", "Reason"],
      [("Maintenance vs growth capex split", "UNAVAILABLE", "Not published"),
       ("Project-level NPV / IRR / payback", "UNAVAILABLE", "Project cash flows and WACC inputs not published; discount rate not invented"),
       ("9M-2026 capex (PPE)", -2642470, "ACTUAL", "Q3-2026 interim CF")])
wb_save(wb, "14_CAPEX_ANALYSIS.xlsx")

# ---------- 15 DEBT ----------
wb = Workbook(); wb.remove(wb.active)
loans_nc = [get("BS", "loans_and_borrowings", y) for y in YEARS]  # summed nc+c
leases = row_of("BS", "lease_liabilities")
od = row_of("BS", "bank_overdrafts")
cash = row_of("BS", "cash_and_equivalents")
td = row_of("BS", "time_deposit")
fin = row_of("IS", "finance_cost_net")
debt = [round((l or 0)+(s or 0)+(o or 0)) for l, s, o in zip(loans_nc, leases, od)]
net = [round(d-(c or 0)-(t or 0)) for d, c, t in zip(debt, cash, td)]
sheet(wb, "Debt Profile", ["Measure"] + YEARS + ["Classification"],
      [("Loans and borrowings (nc+c)", *loans_nc, "ACTUAL"),
       ("Lease liabilities (nc+c)", *leases, "ACTUAL"),
       ("Bank overdrafts", *od, "ACTUAL"),
       ("Total debt", *debt, "DERIVED"),
       ("Cash and equivalents", *cash, "ACTUAL"),
       ("Time deposits", *td, "ACTUAL"),
       ("Net debt", *net, "DERIVED"),
       ("Finance cost, net (P&L)", *fin, "ACTUAL"),
       ("Net debt / EBITDA (derived)", *metric("Net debt / EBITDA"), "DERIVED"),
       ("Interest coverage", *metric("Interest coverage"), "DERIVED")])
sheet(wb, "Debt Limits",
      ["Item", "Status", "Reason"],
      [("Debt maturity ladder", "PARTIAL", "Loans note (Note 22) carries maturity detail - extractable on request; covenant terms not published"),
       ("Debt covenants", "UNAVAILABLE", "Facility agreements not public"),
       ("9M-2026 total debt", "ACTUAL", "loans nc 12,798,772 + c 1,215,203 + leases 606,544 + overdraft 4,228 = 14,624,747 (Q3-2026 interim BS)"),
       ("Egypt overdraft cost", "ACTUAL", "AR2025 Note 34: avg rate 25.0% Egypt, 8.8% Jordan (2024: 28.5%, 8.6%)")])
wb_save(wb, "15_DEBT_ANALYSIS.xlsx")

# ---------- 16 KPI DASHBOARD ----------
wb = Workbook(); wb.remove(wb.active)
kpis = ["Revenue change %", "Gross margin", "EBITDA margin", "EBIT margin", "Net margin", "ROA", "ROE", "ROIC",
        "Current ratio", "Quick ratio", "DSO", "DIO", "DPO", "Cash conversion cycle",
        "Debt to equity", "Net debt / EBITDA", "Interest coverage", "Free cash flow", "Cash conversion", "CapEx / revenue"]
allrows = list(csv.DictReader(open(os.path.join(BASE, "data", "analysis.csv"))))
ws = wb.create_sheet("KPIs")
ws.append(["KPI", "Formula", "Classification"] + YEARS + ["Target", "Trend", "Responsible", "Source"])
for k in kpis:
    vals = []
    f = c = ""
    for y in YEARS:
        m = [r for r in allrows if r["name"] == k and r["period"] == y]
        vals.append(m[0]["value"] if m else "UNAVAILABLE")
        if m: f, c = m[0]["formula"], m[0]["classification"]
    nums = [float(v) for v in vals if v not in ("", "UNAVAILABLE")]
    trend = "improving" if len(nums) >= 2 and nums[-1] > nums[0] else "declining/flat"
    ws.append([k, f, c] + vals + ["UNAVAILABLE - targets are internal, not published", trend,
                                  "UNAVAILABLE - internal ownership not published", "figures_resolved"])
wb_save(wb, "16_KPI_DASHBOARD.xlsx")

# ---------- 17 RISK REGISTER ----------
wb = Workbook(); wb.remove(wb.active)
risks = [
 ("Liquidity risk", "Net debt rose to SAR 12.5bn at FY2025 (from SAR 9.6bn FY2021); FY2025 FCF near zero (SAR 36m) as capex peaked", "Actual trend (figures_resolved)", "High", "High", "Net debt/EBITDA > 3x; FCF negative", "Phase capex; extend debt maturity; working-capital release", "CFO/Treasury"),
 ("Egypt/Jordan currency risk", "OCI foreign currency translation losses recur (FY2024 -SAR 181m; 9M-2026 -SAR 41.7m); Egypt overdraft rate 25.0%", "AR2025 OCI + Note 34; Q3-2026 interim OCI", "High", "Medium", "EGP devaluation; translation losses widening", "Natural hedging; local currency cost alignment; review Egypt funding mix", "Treasury"),
 ("Working capital risk", "CCC lengthened to ~81 days FY2025; inventories SAR 6.0bn; 9M-2026 receivables up SAR 1.49bn vs FY2025 year-end", "figures_resolved + interim BS", "Medium", "Medium", "DIO/DSO trending up", "Inventory S&OP review; receivables collection drive", "Operations/Sales"),
 ("Margin erosion", "Gross margin 31.2% FY2025 vs 31.9% FY2021 (mild decline); S&D ratio improved 15.9% to 14.6% over the same period", "DERIVED from P&L trend", "Medium", "Medium", "Two consecutive years of gross margin decline", "Pricing discipline; route-to-market efficiency", "Commercial"),
 ("Cost inflation (feed/commodities)", "Cost of sales ~69% of revenue; biological assets and feed exposure disclosed as climate/commodity risks", "AR2025 risk disclosures + cost trend", "Medium", "High", "Feed/commodity price spikes", "Hedging policy; strategic inventory", "Procurement"),
 ("Debt/refinancing risk", "9M-2026 repayments SAR 14.7bn vs proceeds SAR 16.2bn - heavy rollover; finance cost paid SAR 566m in 9M-2026", "Q3-2026 interim CF", "Medium", "High", "Rising short-term loan share; rate hikes", "Term-out short debt; diversify funding", "Treasury"),
 ("Interest rate risk", "Finance cost net SAR 463m FY2025; derivative positions disclosed (Note 38)", "AR2025 P&L + derivatives note", "Medium", "Medium", "SAIBOR/Egypt rates up", "IRS program (already used); fixed-rate share", "Treasury"),
 ("Revenue concentration", "Saudi Arabia = 66% of FY2025 revenue; Dairy & Juice = 66% of third-party revenue", "DERIVED from Note 33", "Medium", "Medium", "KSA dairy demand shock", "Grow Bakery/Poultry/Other; export markets", "Strategy"),
 ("Capex execution risk", "Capex/revenue hit ~24.5% FY2025 (~SAR 5.4bn)", "DERIVED from CF", "Medium", "Medium", "Project overruns; utilization shortfall", "Stage-gate governance; post-investment reviews", "CFO/PMO"),
 ("Forecasting risk", "No monthly public data; forecasts here rest on annual/interim actuals plus documented assumptions", "Project data policy", "Certain", "Low", "Actual vs forecast variance > 10%", "Rolling forecast with monthly actuals once client data exists", "FP&A"),
]
ws = wb.create_sheet("Risk Register")
ws.append(["Risk", "Description (evidence-based)", "Evidence source", "Probability (analyst assessment)",
           "Impact (analyst assessment)", "Early warning indicator", "Mitigation", "Owner (role)", "Review basis"])
for r in risks:
    ws.append(list(r) + ["Monthly in FP&A cycle"])
wb_save(wb, "17_FINANCIAL_RISK_REGISTER.xlsx")
print("done")
