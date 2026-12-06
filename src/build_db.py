#!/usr/bin/env python3
"""NEXUS FP&A - build the resolved historical financial database.

Reads data/figures_raw.csv (every extracted figure, all sources) and produces:
  data/figures_resolved.csv  - one row per (statement, canonical, section, part, period)
                               using the LATEST source presentation; restated cells flagged.
  data/nexus_fpa.db          - SQLite: sources, figures_raw, figures_resolved
  reports/03_HISTORICAL_FINANCIAL_DATABASE.xlsx - human-readable resolved statements

Resolution rules (documented, never silent):
- If all sources agree: value is verified-cross-source (2+ sources) or extracted-single-source.
- If sources disagree (restatement/reclassification): use the LATER annual report's value,
  status "restated-later-presentation"; both values stay in figures_raw.
"""
import csv, os, re, sqlite3
from collections import defaultdict

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(BASE, "data", "figures_raw.csv")
rows = list(csv.DictReader(open(RAW)))

def ar_year(doc):
    m = re.search(r"AR(\d{4})", doc)
    return int(m.group(1)) if m else 0

cells = defaultdict(list)
for r in rows:
    key = (r["statement"], r["account_canonical"], r["section"], r["part"], r["period"])
    cells[key].append(r)

resolved = []
for key, rs in sorted(cells.items()):
    stmt, canon, section, part, period = key
    rs_sorted = sorted(rs, key=lambda r: ar_year(r["source_doc"]))
    latest = rs_sorted[-1]
    vals = {round(float(r["value_sar_000"]), 3) for r in rs}
    if len(vals) == 1:
        status = "verified-cross-source" if len(rs) > 1 else "extracted-single-source"
        restated_from = ""
    else:
        status = "restated-later-presentation-used"
        restated_from = "; ".join(
            f"{r['source_doc']}: {r['value_sar_000']}" for r in rs_sorted[:-1])
    resolved.append({
        "statement": stmt, "account_canonical": canon, "account_label": latest["account_label"],
        "section": section, "part": part, "period": period,
        "value_sar_000": latest["value_sar_000"],
        "classification": "ACTUAL", "verification_status": status,
        "source_doc": latest["source_doc"], "source_url": latest["source_url"],
        "sources_agreeing": len(rs), "restated_earlier_values": restated_from,
        "extraction_date": "2026-12-06",
    })

out_csv = os.path.join(BASE, "data", "figures_resolved.csv")
with open(out_csv, "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(resolved[0].keys()))
    w.writeheader(); w.writerows(resolved)

db_path = os.path.join(BASE, "data", "nexus_fpa.db")
if os.path.exists(db_path):
    os.remove(db_path)
con = sqlite3.connect(db_path)
con.execute("""CREATE TABLE sources(
  source_doc TEXT PRIMARY KEY, source_url TEXT, document TEXT, period TEXT,
  fetched_at TEXT, verification TEXT)""")
con.execute("""CREATE TABLE figures_raw(
  statement TEXT, account_label TEXT, account_canonical TEXT, section TEXT, part TEXT,
  period TEXT, value_sar_000 REAL, source_doc TEXT, source_url TEXT, classification TEXT,
  extraction_date TEXT, verification_status TEXT, notes TEXT)""")
con.execute("""CREATE TABLE figures_resolved(
  statement TEXT, account_canonical TEXT, account_label TEXT, section TEXT, part TEXT,
  period TEXT, value_sar_000 REAL, classification TEXT, verification_status TEXT,
  source_doc TEXT, source_url TEXT, sources_agreeing INT, restated_earlier_values TEXT,
  extraction_date TEXT,
  PRIMARY KEY(statement, account_canonical, section, part, period))""")
fl = list(csv.DictReader(open(os.path.join(BASE, "data-raw", "FETCH_LOG.csv"))))
for r in fl:
    con.execute("INSERT OR REPLACE INTO sources VALUES(?,?,?,?,?,?)",
                (r["file"], r["source_url"], r["document"], r["period"], r["fetched_at"], r["verification"]))
for r in rows:
    con.execute("INSERT INTO figures_raw VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (r["statement"], r["account_label"], r["account_canonical"], r["section"], r["part"],
                 r["period"], r["value_sar_000"], r["source_doc"], r["source_url"], r["classification"],
                 r["extraction_date"], r["verification_status"], r["notes"]))
for r in resolved:
    con.execute("INSERT INTO figures_resolved VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (r["statement"], r["account_canonical"], r["account_label"], r["section"], r["part"],
                 r["period"], r["value_sar_000"], r["classification"], r["verification_status"],
                 r["source_doc"], r["source_url"], r["sources_agreeing"], r["restated_earlier_values"],
                 r["extraction_date"]))
con.commit()

# Excel deliverable 03: resolved statements, one sheet per statement
from openpyxl import Workbook
wb = Workbook(); wb.remove(wb.active)
PERIODS = ["FY2021", "FY2022", "FY2023", "FY2024", "FY2025"]
ORDER = {
 "BS": ["property_plant_equipment","long_term_prepayments","right_of_use_assets","intangible_assets_goodwill",
        "biological_assets","investments","investment_associate_jv","equity_investment",
        "derivative_financial_instruments","deferred_tax_assets","total_non_current_assets",
        "inventories","trade_receivables_prepayments_other","time_deposit","cash_and_equivalents",
        "total_current_assets","total_assets",
        "share_capital","statutory_reserve","treasury_shares","other_reserves","retained_earnings",
        "equity_attributable_parent","non_controlling_interests","total_equity",
        "loans_and_borrowings","lease_liabilities","employee_retirement_benefits","deferred_tax_liabilities",
        "total_non_current_liabilities","bank_overdrafts","zakat_payable","income_tax_payable",
        "trade_and_other_payables","total_current_liabilities","total_liabilities","total_equity_and_liabilities"],
 "IS": ["revenue","cost_of_sales","gross_profit","selling_distribution_expenses","admin_expenses",
        "other_expenses_net","impairment_loss_financial_assets","operating_profit","finance_cost_net",
        "share_of_results_associate","profit_before_zakat_tax","zakat","income_tax","zakat_and_income_tax",
        "profit_for_year","profit_attributable_shareholders","profit_attributable_nci","eps_basic","eps_diluted",
        "oci_net_of_tax","total_comprehensive_income"],
 "CF": ["cf_profit_for_year","cf_depreciation_ppe","cf_depreciation_rou","cf_depreciation_biological",
        "cf_amortization_intangibles","cf_amortization_prepayments","cf_operating_before_wc",
        "cf_wc_inventories","cf_wc_biological","cf_wc_receivables","cf_wc_payables","cf_working_capital_change",
        "cf_zakat_tax_paid","cfo","capex_ppe","capex_intangibles","capex_biological","cfi",
        "debt_proceeds","debt_repayments","finance_cost_paid","dividends_paid","cff",
        "net_change_in_cash","cash_opening","fx_effect_on_cash","cash_closing"],
}
by = defaultdict(dict)
label_of = {}
for r in resolved:
    k = (r["statement"], r["account_canonical"])
    by[k][r["period"]] = r
    label_of[k] = r["account_label"]
NAMES = {"BS": "Balance Sheet", "IS": "Income Statement", "CF": "Cash Flow"}
for stmt in ("BS", "IS", "CF"):
    ws = wb.create_sheet(NAMES[stmt])
    ws.append(["Account (canonical)", "Published label"] + PERIODS +
              ["Classification", "Verification", "Source (latest)"])
    for canon in ORDER[stmt]:
        # multi-section accounts (e.g. lease liabilities nc+c) appear once per section, summed in analytics
        variants = [(k, by[k]) for k in by if k[0] == stmt and k[1] == canon]
        if not variants:
            continue
        for (s, c), per in variants:
            row = per.get("FY2025") or list(per.values())[0]
            vals = [per.get(p, {}).get("value_sar_000", "") for p in PERIODS]
            ws.append([canon, row["account_label"]] + vals +
                      ["ACTUAL", row["verification_status"], row["source_doc"]])
os.makedirs(os.path.join(BASE, "reports"), exist_ok=True)
wb.save(os.path.join(BASE, "reports", "03_HISTORICAL_FINANCIAL_DATABASE.xlsx"))

from collections import Counter
c = Counter(r["verification_status"] for r in resolved)
print("resolved cells:", len(resolved), dict(c))
print("db:", db_path)
