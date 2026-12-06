#!/usr/bin/env python3
"""NEXUS FP&A - Financial Validation Engine.

Runs the charter's mandatory validation tests over data/figures_raw.csv.
Never modifies source figures; differences are reported, not forced.

Outputs:
  data/validation_results.csv
  reports/04_FINANCIAL_DATA_VALIDATION.xlsx
"""
import csv, os
from collections import defaultdict

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROWS = list(csv.DictReader(open(os.path.join(BASE, "data", "figures_raw.csv"))))

def series(stmt, canon, section=None, part=None):
    """period -> list of (value, source_doc) across all extracted sources."""
    out = defaultdict(list)
    for r in ROWS:
        if r["statement"] != stmt or r["account_canonical"] != canon:
            continue
        if section is not None and r.get("section", "") != section:
            continue
        if part is not None and r.get("part", "") != part:
            continue
        out[r["period"]].append((float(r["value_sar_000"]), r["source_doc"]))
    return out

def val(stmt, canon, period, section=None, part=None):
    """Consensus value: all extracted sources must agree, else None."""
    vs = series(stmt, canon, section, part).get(period, [])
    if not vs:
        return None
    vals = {round(v, 3) for v, _ in vs}
    return vs[0][0] if len(vals) == 1 else None

YEARS = [f"FY{y}" for y in range(2021, 2026)]
results = []

def check(rule, expected, actual, period, explanation, source):
    if expected is None or actual is None:
        status = "UNAVAILABLE"
        diff = None
    else:
        diff = round(actual - expected, 3)
        status = "PASS" if abs(diff) < 0.5 else "FAIL"
    results.append({
        "rule": rule, "period": period, "expected": expected, "actual": actual,
        "difference": diff, "status": status, "explanation": explanation, "source": source,
    })

# 0. Cross-source agreement (comparative figures consistency)
disagreements = 0
cells = defaultdict(list)
for r in ROWS:
    key = (r["statement"], r["account_canonical"], r.get("section", ""), r.get("part", ""), r["period"])
    cells[key].append((round(float(r["value_sar_000"]), 3), r["source_doc"]))
for (stmt, canon, section, part, period), vs in sorted(cells.items()):
    vals = {v for v, _ in vs}
    if len(vals) > 1:
        disagreements += 1
        docs = sorted({d for _, d in vs})
        results.append({
            "rule": "cross-source-restatement", "period": period,
            "expected": sorted(vals)[0], "actual": sorted(vals)[-1],
            "difference": round(sorted(vals)[-1] - sorted(vals)[0], 3),
            "status": "REVIEW",
            "explanation": (f"{stmt}/{canon} [{section or part or '-'}]: source presentations differ "
                            f"(values {sorted(vals)} across {'; '.join(docs)}). Both are published figures; "
                            "the later source's presentation is a restatement/reclassification of the earlier. "
                            "Resolved dataset uses the LATER source; both values retained in figures_raw."),
            "source": "; ".join(docs)})
results.append({"rule": "cross-source-agreement-summary", "period": "all",
                "expected": 0, "actual": disagreements,
                "difference": disagreements, "status": "PASS" if disagreements == 0 else "REVIEW",
                "explanation": f"{disagreements} account/period cells disagree across sources",
                "source": "all"})

for y in YEARS:
    # 1. Accounting equation
    a = val("BS", "total_assets", y); l = val("BS", "total_liabilities", y); e = val("BS", "total_equity", y)
    check("assets=liabilities+equity", a, None if None in (l, e) else l + e, y,
          "Total Assets vs Total Liabilities + Total Equity", "BS")
    # 2. Stated total E+L equals assets
    el = val("BS", "total_equity_and_liabilities", y)
    check("stated E+L = assets", a, el, y, "Stated Total Equity and Liabilities vs Total Assets", "BS")
    # 3. Asset section subtotals
    nca = val("BS", "total_non_current_assets", y); ca = val("BS", "total_current_assets", y)
    check("non-current+current assets = total", a, None if None in (nca, ca) else nca + ca, y,
          "Asset section subtotals", "BS")
    # 4. Gross profit
    rev = val("IS", "revenue", y); cos = val("IS", "cost_of_sales", y); gp = val("IS", "gross_profit", y)
    check("gross_profit=revenue-cost_of_sales", gp, None if None in (rev, cos) else rev + cos, y,
          "Cost of sales stored as negative; expected = revenue + cost_of_sales", "IS")
    # 5. Operating profit build-up
    op = val("IS", "operating_profit", y)
    parts = [val("IS", k, y) for k in ("gross_profit", "selling_distribution_expenses", "admin_expenses",
                                       "other_expenses_net", "impairment_loss_financial_assets")]
    if op is not None and all(p is not None for p in parts):
        check("operating_profit build-up", op, sum(parts), y,
              "GP + selling + admin + other + impairment (expenses negative)", "IS")
    else:
        check("operating_profit build-up", op, None, y, "inputs missing", "IS")
    # 6. PBT build-up
    pbt = val("IS", "profit_before_zakat_tax", y)
    fc = val("IS", "finance_cost_net", y); shr = val("IS", "share_of_results_associate", y)
    if pbt is not None and op is not None and fc is not None:
        exp = op + fc + (shr or 0)
        check("pbt build-up", pbt, exp, y, "PBT = operating profit + finance cost net + share of associate", "IS")
    # 7. Net income
    ni = val("IS", "profit_for_year", y)
    zak = val("IS", "zakat", y); tax = val("IS", "income_tax", y); comb = val("IS", "zakat_and_income_tax", y)
    if ni is not None and pbt is not None:
        if zak is not None and tax is not None:
            check("net_income build-up", ni, pbt + zak + tax, y, "NI = PBT + zakat + income tax (stored negative)", "IS")
        elif comb is not None:
            check("net_income build-up", ni, pbt + comb, y, "NI = PBT + combined zakat and income tax", "IS")
        else:
            check("net_income build-up", ni, None, y, "tax lines missing", "IS")
    # 8. Attribution
    ps = val("IS", "profit_attributable_shareholders", y, part="P&L"); pn = val("IS", "profit_attributable_nci", y, part="P&L")
    if ni is not None and ps is not None and pn is not None:
        check("profit attribution", ni, ps + pn, y, "shareholders + NCI = profit for year", "IS")
    # 9. Cash flow ties
    cfo, cfi, cff = val("CF", "cfo", y), val("CF", "cfi", y), val("CF", "cff", y)
    nc = val("CF", "net_change_in_cash", y)
    if None not in (cfo, cfi, cff, nc):
        check("net change = cfo+cfi+cff", nc, cfo + cfi + cff, y, "Net change in cash vs section totals", "CF")
    op_c, cl_c, fx = val("CF", "cash_opening", y), val("CF", "cash_closing", y), val("CF", "fx_effect_on_cash", y)
    if None not in (op_c, cl_c, nc):
        fx0 = fx or 0
        check("opening+movement+fx=closing", cl_c, op_c + nc + fx0, y, "Cash walk including FX effect", "CF")
    # 10. Closing cash ties to balance sheet
    bs_cash = val("BS", "cash_and_equivalents", y)
    if cl_c is not None and bs_cash is not None:
        check("CF closing cash = BS cash", bs_cash, cl_c, y, "Balance sheet cash vs cash flow closing cash", "BS/CF")

# 11. Known classification difference: FY2024 total comprehensive income
for r in ROWS:
    if r["account_canonical"] == "total_comprehensive_income" and r["period"] == "FY2024" and r.get("part") == "OCI":
        src = "AR2025-comparative" if "AR2025" in r["source_doc"] else "AR2024-published"
        results.append({"rule": "restatement-classification-check", "period": "FY2024",
                        "expected": None, "actual": float(r["value_sar_000"]), "difference": None,
                        "status": "REVIEW", "source": r["source_doc"],
                        "explanation": f"FY2024 total comprehensive income per {src}: {r['value_sar_000']}"})

os.makedirs(os.path.join(BASE, "data"), exist_ok=True)
with open(os.path.join(BASE, "data", "validation_results.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(results[0].keys()))
    w.writeheader(); w.writerows(results)

from openpyxl import Workbook
wb = Workbook(); ws = wb.active; ws.title = "Validation"
ws.append(["Validation Rule", "Financial Period", "Expected Result", "Actual Result",
           "Difference", "Status", "Explanation", "Source Reference"])
for r in results:
    ws.append([r["rule"], r["period"], r["expected"], r["actual"], r["difference"],
               r["status"], r["explanation"], r["source"]])
os.makedirs(os.path.join(BASE, "reports"), exist_ok=True)
wb.save(os.path.join(BASE, "reports", "04_FINANCIAL_DATA_VALIDATION.xlsx"))

summ = defaultdict(int)
for r in results:
    summ[r["status"]] += 1
print(dict(summ), "total", len(results))
for r in results:
    if r["status"] in ("FAIL", "REVIEW"):
        print(r["status"], r["rule"], r["period"], r["expected"], r["actual"], r["explanation"][:100])
