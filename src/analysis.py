#!/usr/bin/env python3
"""NEXUS FP&A - Historical Financial Analysis engine.

Computes horizontal, vertical, profitability, liquidity, efficiency, leverage and
growth analysis from the resolved database. Every computed figure is DERIVED and
carries formula + inputs + period. EBITDA is DERIVED (not published) with a
documented formula. Writes:
  data/analysis.csv
  reports/05_HISTORICAL_FINANCIAL_ANALYSIS.xlsx
"""
import os, sqlite3, csv
from collections import defaultdict

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
con = sqlite3.connect(os.path.join(BASE, "data", "nexus_fpa.db"))

def get(stmt, canon, period, part=None):
    """Sum across sections (e.g. loans current+non-current). Latest-source values.
    IS reads default to the P&L part (the OCI statement repeats profit lines)."""
    q = "SELECT SUM(value_sar_000) FROM figures_resolved WHERE statement=? AND account_canonical=? AND period=?"
    args = [stmt, canon, period]
    if part is None and stmt == "IS":
        part = "P&L"
    if part is not None:
        q += " AND part=?"; args.append(part)
    return con.execute(q, args).fetchone()[0]

PERIODS = ["FY2020", "FY2021", "FY2022", "FY2023", "FY2024", "FY2025"]
YEARS = PERIODS[1:]

V = {}
for p in PERIODS:
    V[p] = dict(
        revenue=get("IS", "revenue", p),
        cos=get("IS", "cost_of_sales", p),
        gp=get("IS", "gross_profit", p),
        sga_sell=get("IS", "selling_distribution_expenses", p),
        sga_admin=get("IS", "admin_expenses", p),
        other_exp=get("IS", "other_expenses_net", p),
        impairment=get("IS", "impairment_loss_financial_assets", p),
        op=get("IS", "operating_profit", p),
        fin_cost=get("IS", "finance_cost_net", p),
        pbt=get("IS", "profit_before_zakat_tax", p),
        zakat=get("IS", "zakat", p),
        tax=get("IS", "income_tax", p),
        zakat_tax_comb=get("IS", "zakat_and_income_tax", p),
        ni=get("IS", "profit_for_year", p),
        ni_sh=get("IS", "profit_attributable_shareholders", p, part="P&L"),
        assets=get("BS", "total_assets", p),
        nca=get("BS", "total_non_current_assets", p),
        ca=get("BS", "total_current_assets", p),
        liab=get("BS", "total_liabilities", p),
        ncl=get("BS", "total_non_current_liabilities", p),
        cl=get("BS", "total_current_liabilities", p),
        equity=get("BS", "total_equity", p),
        equity_sh=get("BS", "equity_attributable_parent", p),
        cash=get("BS", "cash_and_equivalents", p),
        time_dep=get("BS", "time_deposit", p),
        inv=get("BS", "inventories", p),
        recv=get("BS", "trade_receivables_prepayments_other", p),
        pay=get("BS", "trade_and_other_payables", p),
        loans=get("BS", "loans_and_borrowings", p),
        leases=get("BS", "lease_liabilities", p),
        overdraft=get("BS", "bank_overdrafts", p),
        ppe=get("BS", "property_plant_equipment", p),
        cfo=get("CF", "cfo", p),
        cfi=get("CF", "cfi", p),
        cff=get("CF", "cff", p),
        capex_ppe=get("CF", "capex_ppe", p),
        capex_bio=get("CF", "capex_biological", p),
        capex_int=get("CF", "capex_intangibles", p),
        dep_ppe=get("CF", "cf_depreciation_ppe", p),
        dep_rou=get("CF", "cf_depreciation_rou", p),
        dep_bio=get("CF", "cf_depreciation_biological", p),
        amort_int=get("CF", "cf_amortization_intangibles", p),
        amort_prep=get("CF", "cf_amortization_prepayments", p),
        dividends=get("CF", "dividends_paid", p),
        eps_basic=get("IS", "eps_basic", p),
    )

# DERIVED base measures
for p in PERIODS:
    v = V[p]
    if v["ni"] is None:
        continue
    da = sum(x for x in (v["dep_ppe"], v["dep_rou"], v["dep_bio"], v["amort_int"], v["amort_prep"]) if x)
    v["da_total"] = da
    v["ebitda"] = v["op"] + da if v["op"] is not None else None  # DERIVED
    v["ebit"] = v["op"]
    capex = sum(x for x in (v["capex_ppe"], v["capex_bio"], v["capex_int"]) if x)
    v["capex_total"] = -capex if capex else None  # stored negative in CF
    v["fcf"] = v["cfo"] - v["capex_total"] if v["cfo"] is not None and v["capex_total"] is not None else None
    debt = sum(x for x in (v["loans"], v["leases"], v["overdraft"]) if x)
    v["debt_total"] = debt
    v["net_debt"] = debt - (v["cash"] or 0) - (v["time_dep"] or 0)
    tax_charge = v["zakat"] + v["tax"] if v["zakat"] is not None else v["zakat_tax_comb"]
    v["zakat_tax"] = tax_charge
    v["eff_tax_rate"] = -tax_charge / v["pbt"] if v["pbt"] else None
    v["nopat"] = v["op"] * (1 - v["eff_tax_rate"]) if v["eff_tax_rate"] is not None else None
    v["nwc"] = (v["inv"] or 0) + (v["recv"] or 0) - (v["pay"] or 0)

def avg(p, key):
    i = PERIODS.index(p)
    prev = V[PERIODS[i-1]][key] if i > 0 else None
    cur = V[p][key]
    if prev is None or cur is None:
        return cur
    return (cur + prev) / 2

rows = []
def add(category, name, formula, period, value, unit, interp, classification="DERIVED"):
    rows.append(dict(category=category, name=name, formula=formula, period=period,
                     value=round(value, 4) if isinstance(value, float) else value,
                     unit=unit, interpretation=interp, classification=classification,
                     source="nexus_fpa.db figures_resolved (ACTUAL inputs)"))

for p in YEARS:
    v = V[p]; pv = V[PERIODS[PERIODS.index(p)-1]]
    # Horizontal
    for key, label in (("revenue","Revenue"),("gp","Gross profit"),("ebitda","EBITDA (derived)"),
                       ("ni","Net income"),("assets","Total assets"),("cfo","Operating cash flow")):
        if v[key] is not None and pv[key] is not None:
            ch = v[key]-pv[key]; pct = ch/abs(pv[key])*100 if pv[key] else None
            add("Horizontal", f"{label} change", "current - prior; % = change/|prior|", p, ch, "SAR'000",
                f"{label} {'up' if ch>=0 else 'down'} {pct:.1f}% YoY" if pct is not None else "")
            add("Horizontal", f"{label} change %", "", p, pct, "%", "")
    # Vertical
    if v["revenue"]:
        add("Vertical", "Gross margin", "gross profit / revenue", p, v["gp"]/v["revenue"]*100, "%",
            "Share of revenue retained after cost of sales")
        add("Vertical", "EBITDA margin", "EBITDA(derived) / revenue", p, v["ebitda"]/v["revenue"]*100, "%", "")
        add("Vertical", "EBIT margin", "operating profit / revenue", p, v["ebit"]/v["revenue"]*100, "%", "")
        add("Vertical", "Net margin", "net income / revenue", p, v["ni"]/v["revenue"]*100, "%", "")
        add("Vertical", "S&D expense ratio", "selling & distribution / revenue", p, -v["sga_sell"]/v["revenue"]*100, "%", "")
        add("Vertical", "Admin expense ratio", "admin expenses / revenue", p, -v["sga_admin"]/v["revenue"]*100, "%", "")
    # Profitability
    add("Profitability", "ROA", "net income / avg total assets", p, v["ni"]/avg(p,"assets")*100, "%", "")
    add("Profitability", "ROE", "profit attrib. shareholders / avg equity attrib.", p,
        (v["ni_sh"] or v["ni"])/avg(p,"equity_sh")*100, "%", "")
    ic = avg(p,"equity") + avg(p,"debt_total") - avg(p,"cash")
    add("Profitability", "ROIC", "NOPAT / avg(equity + debt - cash)", p, v["nopat"]/ic*100, "%",
        "NOPAT uses effective zakat/tax rate of the year")
    ce = v["assets"] - v["cl"]
    add("Profitability", "ROCE", "EBIT / (total assets - current liabilities)", p, v["ebit"]/ce*100, "%", "")
    # Liquidity
    add("Liquidity", "Current ratio", "current assets / current liabilities", p, v["ca"]/v["cl"], "x", "")
    bio_cur = con.execute("SELECT SUM(value_sar_000) FROM figures_resolved WHERE statement='BS' AND account_canonical='biological_assets' AND section='Current Assets' AND period=?", (p,)).fetchone()[0] or 0
    add("Liquidity", "Quick ratio", "(current assets - inventories - current biological) / CL", p,
        (v["ca"]-v["inv"]-bio_cur)/v["cl"], "x", "")
    add("Liquidity", "Cash ratio", "(cash + time deposits) / current liabilities", p,
        ((v["cash"] or 0)+(v["time_dep"] or 0))/v["cl"], "x", "")
    add("Liquidity", "Operating cash flow ratio", "CFO / current liabilities", p, v["cfo"]/v["cl"], "x", "")
    # Efficiency (turnover on averages; 365-day periods)
    add("Efficiency", "Asset turnover", "revenue / avg total assets", p, v["revenue"]/avg(p,"assets"), "x", "")
    add("Efficiency", "Inventory turnover", "cost of sales / avg inventories", p, -v["cos"]/avg(p,"inv"), "x", "")
    add("Efficiency", "Receivables turnover", "revenue / avg trade receivables+prepayments", p, v["revenue"]/avg(p,"recv"), "x",
        "Receivables line includes prepayments and other receivables (published presentation)")
    add("Efficiency", "Payables turnover", "cost of sales / avg trade payables", p, -v["cos"]/avg(p,"pay"), "x", "")
    add("Efficiency", "DSO", "avg receivables / revenue * 365", p, avg(p,"recv")/v["revenue"]*365, "days", "")
    add("Efficiency", "DIO", "avg inventories / cost of sales * 365", p, avg(p,"inv")/(-v["cos"])*365, "days", "")
    add("Efficiency", "DPO", "avg payables / cost of sales * 365", p, avg(p,"pay")/(-v["cos"])*365, "days", "")
    dso = avg(p,"recv")/v["revenue"]*365; dio = avg(p,"inv")/(-v["cos"])*365; dpo = avg(p,"pay")/(-v["cos"])*365
    add("Efficiency", "Cash conversion cycle", "DSO + DIO - DPO", p, dso+dio-dpo, "days", "")
    # Leverage
    add("Leverage", "Debt to equity", "total debt (loans+leases+overdraft) / equity", p, v["debt_total"]/v["equity"], "x", "")
    add("Leverage", "Debt to assets", "total debt / total assets", p, v["debt_total"]/v["assets"], "x", "")
    add("Leverage", "Net debt", "debt - cash - time deposits", p, v["net_debt"], "SAR'000", "")
    add("Leverage", "Net debt / EBITDA", "", p, v["net_debt"]/v["ebitda"], "x", "EBITDA derived")
    add("Leverage", "Interest coverage", "operating profit / finance cost net", p, v["op"]/(-v["fin_cost"]), "x", "")
    # Cash flow
    add("Cash flow", "Free cash flow", "CFO - capex (PPE+biological+intangibles)", p, v["fcf"], "SAR'000", "")
    add("Cash flow", "Cash conversion", "CFO / EBITDA", p, v["cfo"]/v["ebitda"], "x", "")
    add("Cash flow", "CapEx / revenue", "", p, v["capex_total"]/v["revenue"]*100, "%", "")
    dscr_den = -(get("CF","finance_cost_paid",p) or 0) - (get("CF","debt_repayments",p) or 0)
    if dscr_den:
        add("Cash flow", "DSCR", "CFO / (finance cost paid + debt repayments)", p,
            v["cfo"]/dscr_den, "x",
            "Cash-flow DSCR on published repayments (repayments include refinancing rollovers)")
    else:
        add("Cash flow", "DSCR", "CFO / (finance cost paid + debt repayments)", p, "UNAVAILABLE", "",
            "Debt repayment or finance-cost-paid lines not published for this period", "UNAVAILABLE")

# Growth + CAGR
def cagr(key, first="FY2021", last="FY2025"):
    a, b = V[first][key], V[last][key]
    if a and b and a > 0:
        return (b/a)**(1/4)-1
    return None
for key, label in (("revenue","Revenue"),("gp","Gross profit"),("ebitda","EBITDA (derived)"),
                   ("ni","Net income"),("assets","Total assets"),("cfo","Operating cash flow")):
    c = cagr(key)
    if c is not None:
        add("Growth", f"{label} CAGR FY2021-FY2025", "(end/start)^(1/4)-1", "FY2021-FY2025", c*100, "%", "")

with open(os.path.join(BASE, "data", "analysis.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
    w.writeheader(); w.writerows(rows)

from openpyxl import Workbook
wb = Workbook(); wb.remove(wb.active)
cats = []
for r in rows:
    if r["category"] not in cats:
        cats.append(r["category"])
for cat in cats:
    ws = wb.create_sheet(cat[:31])
    ws.append(["Measure", "Formula", "Period", "Value", "Unit", "Classification", "Interpretation", "Source"])
    for r in rows:
        if r["category"] == cat:
            ws.append([r["name"], r["formula"], r["period"], r["value"], r["unit"],
                       r["classification"], r["interpretation"], r["source"]])
wb.save(os.path.join(BASE, "reports", "05_HISTORICAL_FINANCIAL_ANALYSIS.xlsx"))
print("analysis rows:", len(rows))
for p in YEARS:
    v = V[p]
    print(p, "rev", v["revenue"], "ebitda", round(v["ebitda"]), "ni", v["ni"],
          "cfo", v["cfo"], "fcf", round(v["fcf"]), "netdebt", round(v["net_debt"]))
