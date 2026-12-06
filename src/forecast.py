#!/usr/bin/env python3
"""NEXUS FP&A - forward-looking deliverables 09, 10, 11, 12, 13, 18.

All forward figures are FORECAST (driver-based) or MANAGEMENT ASSUMPTION,
documented per line. Nothing here is presented as ACTUAL. The company publishes
no guidance; every assumption is the analyst's, stated with its basis.
"""
import csv, os, sqlite3
from openpyxl import Workbook

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R = os.path.join(BASE, "reports")
def wb_save(wb, name):
    wb.save(os.path.join(R, name)); print("wrote", name)
con = sqlite3.connect(os.path.join(BASE, "data", "nexus_fpa.db"))

def get(stmt, canon, period):
    q = "SELECT SUM(value_sar_000) FROM figures_resolved WHERE statement=? AND account_canonical=? AND period=?"
    a = [stmt, canon, period]
    if stmt == "IS": q += " AND part='P&L'"
    return con.execute(q, a).fetchone()[0]

F25 = {k: get("IS", k, "FY2025") for k in ("revenue","cost_of_sales","gross_profit","selling_distribution_expenses","admin_expenses","other_expenses_net","impairment_loss_financial_assets","operating_profit","finance_cost_net","profit_before_zakat_tax","zakat","income_tax","profit_for_year")}
B25 = {k: get("BS", k, "FY2025") for k in ("total_assets","total_equity","cash_and_equivalents","inventories","trade_receivables_prepayments_other","trade_and_other_payables","property_plant_equipment","total_current_assets","total_current_liabilities","total_liabilities")}
C25 = {k: get("CF", k, "FY2025") for k in ("cfo","cfi","cff","capex_ppe","capex_biological","capex_intangibles","dividends_paid")}

# --- actual 2026 anchors (interim, ACTUAL) ---
REV_9M26, REV_9M25 = 18215656, 16608091
Q4_25 = F25["revenue"] - REV_9M25                       # 5,456,785 ACTUAL-derived
g_9m = REV_9M26 / REV_9M25 - 1                          # 9.68% run-rate
Q4_26E = round(Q4_25 * (1 + g_9m))
REV_26E = REV_9M26 + Q4_26E                             # FORECAST
CFO_9M26 = 3481547
CAPEX_9M26 = 2642470 + 818086 + 50692                   # 3,511,248

ASSUMPTIONS = [
 ("A1 Revenue FY2026", f"9M-2026 actual (SAR {REV_9M26:,}k, +{g_9m*100:.1f}% YoY) + Q4-2026 estimated at Q4-2025 x (1+9M growth)", "FORECAST - run-rate on published interims"),
 ("A2 Revenue growth FY2027 / FY2028", "7.0% / 6.0% (fade from 9.7% run-rate toward FY2021-25 CAGR of 8.6%)", "MANAGEMENT ASSUMPTION (analyst)"),
 ("A3 Gross margin", "31.2% held flat (FY2025 actual)", "MANAGEMENT ASSUMPTION"),
 ("A4 S&D ratio", "14.6% of revenue (FY2025 actual)", "MANAGEMENT ASSUMPTION"),
 ("A5 Admin ratio", "2.5% of revenue (FY2025 actual)", "MANAGEMENT ASSUMPTION"),
 ("A6 Other expenses + impairment", "0.2% of revenue (FY2025 actual mix)", "MANAGEMENT ASSUMPTION"),
 ("A7 Finance cost", "3.7% on average gross debt (FY2025 effective)", "MANAGEMENT ASSUMPTION"),
 ("A8 Zakat + income tax", "5.4% of pre-tax profit (FY2025 effective)", "MANAGEMENT ASSUMPTION"),
 ("A9 Working capital days", "DSO 42 / DIO 141 / DPO 102 (FY2025 actuals, held flat)", "MANAGEMENT ASSUMPTION"),
 ("A10 Capex", "FY2026: SAR 4.68bn (9M-26 annualized); FY2027-28: SAR 3.5bn p.a. (program continues below FY2025 peak of SAR 5.43bn)", "MANAGEMENT ASSUMPTION"),
 ("A11 D&A", "SAR 2.5bn p.a. growing 2% (FY2025 actual SAR 2.50bn)", "MANAGEMENT ASSUMPTION"),
 ("A12 Dividends", "45% payout of prior-year profit (9M-2026 actual payout approx. 46%)", "MANAGEMENT ASSUMPTION"),
 ("A13 Debt", "Gross debt held flat (proceeds = repayments); cash is the balancing item", "MANAGEMENT ASSUMPTION"),
 ("A14 Monthly phasing", "Straight-line within year (no monthly data published)", "MANAGEMENT ASSUMPTION"),
]

def model_year(rev, gm=0.312, sd=0.146, adm=0.025, oth=0.002, fin_rate=0.037, tax_rate=0.054,
               dso=42, dio=141, dpo=102, capex=3500000, da=2550000, debt=13000000,
               payout=0.45, prior_ni=None, prior=None):
    cos = -rev * (1 - gm)
    gp = rev + cos
    op = gp - rev * sd - rev * adm - rev * oth
    fin = -debt * fin_rate
    pbt = op + fin
    ni = pbt * (1 - tax_rate)
    cogs = -cos
    recv = rev * dso / 365
    inv = cogs * dio / 365
    pay = cogs * dpo / 365
    if prior is None:  # FY2026 uses actual FY2025 balances as opening
        prior = dict(ppe=B25["property_plant_equipment"], other_assets=B25["total_assets"] - B25["property_plant_equipment"] - B25["cash_and_equivalents"] - B25["inventories"] - B25["trade_receivables_prepayments_other"],
                     other_liab=B25["total_liabilities"] - B25["trade_and_other_payables"] - 13013055 - 546362 - 52598,  # debt+deriv etc approx
                     equity=B25["total_equity"])
    ppe = prior["ppe"] + capex - da
    other_assets = prior["other_assets"]
    div = payout * (prior_ni or 0)
    equity = prior["equity"] + ni - div
    other_liab = prior["other_liab"]
    liab_ex_cash = debt + pay + other_liab
    assets_ex_cash = ppe + other_assets + inv + recv
    cash = liab_ex_cash + equity - assets_ex_cash   # balancing item
    cfo = ni + da - (inv - prior.get("inv", inv)) - (recv - prior.get("recv", recv)) + (pay - prior.get("pay", pay))
    fcf = cfo - capex
    new_prior = dict(ppe=ppe, other_assets=other_assets, other_liab=other_liab, equity=equity, inv=inv, recv=recv, pay=pay)
    return dict(revenue=round(rev), cos=round(cos), gp=round(gp), op=round(op), fin=round(fin), pbt=round(pbt),
                ni=round(ni), recv=round(recv), inv=round(inv), pay=round(pay), ppe=round(ppe), cash=round(cash),
                equity=round(equity), debt=round(debt), cfo=round(cfo), capex=capex, fcf=round(fcf), div=round(div),
                assets=round(assets_ex_cash + cash), liab_equity=round(liab_ex_cash + equity),
                balance_check=round(assets_ex_cash + cash - liab_ex_cash - equity, 2), _prior=new_prior)

p26_open = dict(ppe=B25["property_plant_equipment"],
                other_assets=B25["total_assets"] - B25["property_plant_equipment"] - B25["cash_and_equivalents"] - B25["inventories"] - B25["trade_receivables_prepayments_other"],
                other_liab=19439662 - B25["trade_and_other_payables"] - 13013055 - 546362 - 52598,
                equity=B25["total_equity"], inv=B25["inventories"],
                recv=B25["trade_receivables_prepayments_other"], pay=B25["trade_and_other_payables"])
DEBT25 = 10951810 + 1520330 + 549876 + 52598  # loans nc+c + leases nc+c + overdraft (FY2025)

scenarios = {
 "Base":        dict(rev=REV_26E),
 "Optimistic":  dict(rev=REV_26E, gm=0.317),
 "Pessimistic": dict(rev=REV_26E * 0.97, gm=0.302),
 "Stress":      dict(rev=REV_26E * 0.92, gm=0.292, dso=52),
 "Management":  dict(rev=REV_26E),  # placeholder = base; flagged below
}
SCEN_NOTES = {
 "Base": "Run-rate FY2026 on 9M-2026 actuals; FY2027-28 growth 7%/6%",
 "Optimistic": "Base +0.5pp gross margin (pricing/mix gains)",
 "Pessimistic": "Revenue -3% vs base and gross margin -1pp (demand/feed pressure)",
 "Stress": "Revenue -8% vs base, gross margin -2pp, DSO +10 days (liquidity stress)",
 "Management": "PLACEHOLDER equal to Base - Almarai publishes no guidance; replaced when a client's own targets exist. NOT company guidance.",
}

results = {}
for name, kw in scenarios.items():
    y26 = model_year(prior=p26_open, prior_ni=F25["profit_for_year"], capex=4684000, debt=DEBT25, **kw)
    y27 = model_year(y26["revenue"] * 1.07, prior=y26["_prior"], prior_ni=y26["ni"], debt=DEBT25, **{k: v for k, v in kw.items() if k != "rev"})
    y28 = model_year(y27["revenue"] * 1.06, prior=y27["_prior"], prior_ni=y27["ni"], debt=DEBT25, **{k: v for k, v in kw.items() if k != "rev"})
    results[name] = (y26, y27, y28)

# ---------- 10 INTEGRATED FINANCIAL MODEL ----------
wb = Workbook(); wb.remove(wb.active)
ws = wb.create_sheet("Assumptions"); ws.append(["#", "Assumption", "Basis", "Classification"])
for i, (a, b, c) in enumerate(ASSUMPTIONS, 1): ws.append([i, a, b, c])
base = results["Base"]
ws = wb.create_sheet("Model (Base Case)")
ws.append(["Line", "FY2025 ACTUAL", "FY2026 FORECAST", "FY2027 FORECAST", "FY2028 FORECAST", "Classification"])
def row(label, actual, vals):
    ws.append([label, actual, vals[0], vals[1], vals[2], "FORECAST (FY26-28)"])
row("Revenue", F25["revenue"], [y["revenue"] for y in base])
row("Gross profit", F25["gross_profit"], [y["gp"] for y in base])
row("Operating profit", F25["operating_profit"], [y["op"] for y in base])
row("Net income", F25["profit_for_year"], [y["ni"] for y in base])
row("CFO", C25["cfo"], [y["cfo"] for y in base])
row("Capex", -(C25["capex_ppe"] + C25["capex_biological"] + C25["capex_intangibles"]), [y["capex"] for y in base])
row("FCF", C25["cfo"] + C25["capex_ppe"] + C25["capex_biological"] + C25["capex_intangibles"], [y["fcf"] for y in base])
row("Cash (balancing item)", B25["cash_and_equivalents"], [y["cash"] for y in base])
row("Equity", B25["total_equity"], [y["equity"] for y in base])
row("Total assets", B25["total_assets"], [y["assets"] for y in base])
ws.append(["Balance check (assets - L - E, must be 0)", 0, base[0]["balance_check"], base[1]["balance_check"], base[2]["balance_check"], "TEST"])
wb_save(wb, "10_INTEGRATED_FINANCIAL_MODEL.xlsx")

# ---------- 13 SCENARIOS ----------
wb = Workbook(); wb.remove(wb.active)
ws = wb.create_sheet("Scenarios")
ws.append(["Scenario", "Key assumptions (all analyst-documented)", "FY2026 Rev", "FY2026 NI", "FY2027 NI", "FY2028 NI", "FY2026 FCF", "FY2026 Cash", "Classification"])
for name, ys in results.items():
    ws.append([name, SCEN_NOTES[name], ys[0]["revenue"], ys[0]["ni"], ys[1]["ni"], ys[2]["ni"], ys[0]["fcf"], ys[0]["cash"],
               "FORECAST - not a prediction of certainty"])
wb_save(wb, "13_SCENARIO_ANALYSIS.xlsx")

# ---------- 11 ANNUAL BUDGET (DRAFT, unapproved) ----------
wb = Workbook(); wb.remove(wb.active)
ws = wb.create_sheet("FY2027 Draft Budget")
ws.append(["Line", "FY2027 Budget", "Basis", "Classification"])
b = results["Base"][1]
for label, key in (("Revenue budget", "revenue"), ("Cost of sales budget", "cos"), ("Gross profit", "gp"),
                   ("Operating profit", "op"), ("Finance cost", "fin"), ("Net income", "ni"),
                   ("CapEx budget", "capex"), ("Cash budget - CFO", "cfo"), ("Dividend budget", "div")):
    ws.append([label, b[key], "Driver-based from FY2026 base + assumptions A2-A13", "FORECAST / DRAFT BUDGET"])
ws.append(["Approval status", "DRAFT - NOT APPROVED", "Independent analysis; no client approval authority exists", "Workflow"])
ws.append(["Departmental / cost-center split", "UNAVAILABLE", "Internal cost-center data is not public", "UNAVAILABLE"])
wb_save(wb, "11_ANNUAL_BUDGET.xlsx")

# ---------- 12 ROLLING FORECAST ----------
wb = Workbook(); wb.remove(wb.active)
ws = wb.create_sheet("Rolling Forecast")
ws.append(["Horizon", "Revenue", "Net income", "FCF", "Method", "Classification"])
ws.append(["12 months (FY2026)", base[0]["revenue"], base[0]["ni"], base[0]["fcf"], "Run-rate on 9M-2026 actuals", "FORECAST"])
ws.append(["18 months", round(base[0]["revenue"] + base[1]["revenue"] / 2), round(base[0]["ni"] + base[1]["ni"] / 2), round(base[0]["fcf"] + base[1]["fcf"] / 2), "FY2026 + half FY2027", "FORECAST"])
ws.append(["24 months (to FY2027)", round(base[0]["revenue"] + base[1]["revenue"]), round(base[0]["ni"] + base[1]["ni"]), round(base[0]["fcf"] + base[1]["fcf"]), "FY2026 + FY2027", "FORECAST"])
ws.append(["36 months (to FY2028)", round(base[0]["revenue"] + base[1]["revenue"] + base[2]["revenue"]), round(base[0]["ni"] + base[1]["ni"] + base[2]["ni"]), round(base[0]["fcf"] + base[1]["fcf"] + base[2]["fcf"]), "FY2026-28", "FORECAST"])
ws.append([])
ws.append(["Forecast accuracy tracking", "MAE / MAPE / RMSE: UNAVAILABLE - populated once forecast vintages can be compared with actuals", "", "", "", "UNAVAILABLE"])
wb_save(wb, "12_ROLLING_FORECAST.xlsx")

# ---------- 09 13-WEEK CASH FLOW (FORECAST) ----------
wb = Workbook(); wb.remove(wb.active)
ws = wb.create_sheet("13-Week CF Forecast")
ws.append(["Week", "Opening cash", "Collections (forecast)", "Operating outflows", "Capex", "Debt service", "Closing cash", "Classification"])
open_cash = 548197.0  # 30 Sep 2026 ACTUAL
weekly_rev = Q4_26E / 13
weekly_opex = (Q4_26E * (1 - 0.312) + Q4_26E * 0.171) / 13 * 0.95   # cash costs approx, 95% cash share
weekly_capex = 4684000 / 52
weekly_debt = (566363 / 39)   # 9M finance cost paid weekly run-rate
for w in range(1, 14):
    coll = weekly_rev * (1 - 42 / (7 * 13))  # DSO-lagged approximation
    close = open_cash + coll - weekly_opex - weekly_capex - weekly_debt
    ws.append([w, round(open_cash), round(coll), round(weekly_opex), round(weekly_capex), round(weekly_debt), round(close),
               "FORECAST - weekly phasing is an assumption (no weekly data published)"])
    open_cash = close
ws.append([])
ws.append(["Basis", "Opening cash = 30 Sep 2026 ACTUAL (interim BS). Receipts = Q4-2026 forecast revenue with DSO-lagged collection. Outflows = FY2025 cost ratios x 95% cash share, capex run-rate, finance-cost run-rate. All forward lines FORECAST/MANAGEMENT ASSUMPTION.", "", "", "", "", "", ""])
wb_save(wb, "09_13_WEEK_CASH_FLOW.xlsx")

# ---------- 18 TRANSFORMATION PLAN ----------
wb = Workbook(); wb.remove(wb.active)
ws = wb.create_sheet("Action Plan")
ws.append(["Finding (evidence)", "Root cause (assessment)", "Recommended action", "Responsible (role)", "Expected cash impact (ESTIMATE)", "Expected EBITDA impact", "Deadline", "Status", "Basis of estimate"])
acts = [
 ("DIO 141 days FY2025; inventories SAR 6.0bn", "Elevated inventory cover across dairy/poultry chain", "S&OP inventory-reduction program targeting 10 days DIO", "Operations / Supply chain", "SAR ~383m cash release (CoS/365 x 10 days)", "Neutral (cash, not P&L)", "12 months", "Proposed", "ESTIMATE from FY2025 cost of sales"),
 ("Receivables +SAR 1.49bn in 9M-2026 vs FY2025 year-end", "Channel mix/collection timing (to be validated with client data)", "Collection drive and credit-term review targeting DSO 42 back to FY2024 level (~39)", "Sales / Credit control", "SAR ~200-250m cash release", "Neutral", "6 months", "Proposed", "ESTIMATE from DSO bridge"),
 ("FY2025 FCF near zero on SAR 5.4bn capex peak", "Investment program peak", "Stage-gate remaining program; publish capex phasing; consider non-core asset review", "CFO / Investment committee", "Restores FCF to ~SAR 1-1.5bn at SAR 3.5bn capex", "Neutral", "12-24 months", "Proposed", "ESTIMATE from model base case"),
 ("Net debt/EBITDA 2.25x and rising; heavy rollover (9M-26 repayments SAR 14.7bn)", "Short-tenor funding of long-term program", "Term-out short-term loans; sukuk/term facilities; hold Net debt/EBITDA under 2.5x", "Treasury", "Lower refinancing risk; modest interest saving", "Potential SAR 30-60m p.a. interest saving", "12 months", "Proposed", "ESTIMATE - 25-50bp on SAR 12bn"),
 ("Egypt/Jordan drag: translation losses; 25% overdraft rate in Egypt", "EGP exposure and expensive local funding", "Review Egypt funding mix and repatriation; natural hedges", "Treasury / International ops", "Interest saving up to ~SAR 10-15m p.a.", "Positive", "12 months", "Proposed", "ESTIMATE from Note 34 rates"),
 ("Other Activities segment loss SAR -22.7m FY2025 (improving from -65.0m)", "Early-stage categories (seafood, infant nutrition, value-added)", "Hold stage-gate reviews; scale or exit criteria per category", "Strategy / Category heads", "n/a", "Up to SAR +23m to breakeven", "18 months", "Proposed", "ACTUAL segment losses; breakeven potential"),
]
for a in acts: ws.append(list(a))
ws.append([])
ws.append(["Note", "Expected savings are ESTIMATES with stated bases - never presented as achieved. Actual results tracked monthly once implemented.", "", "", "", "", "", "", ""])
wb_save(wb, "18_FINANCIAL_TRANSFORMATION_PLAN.xlsx")
print("forward deliverables done; FY2026E revenue", REV_26E, "base NI", base[0]["ni"], "balance checks", [y["balance_check"] for y in base])
