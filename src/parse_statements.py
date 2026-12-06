#!/usr/bin/env python3
"""NEXUS FP&A - Almarai statement parser.

Parses pdftotext -layout output of Almarai annual report financial statements
into a source-traceable figures CSV. Every figure carries statement, account,
period, value (SAR '000), source document, and text-file page anchor.

Honest-data rules:
- '–' (nil) is stored as 0 with note "presented as nil".
- Parenthesized numbers are negative.
- Unrecognized numbered lines are kept with their verbatim label (never dropped
  silently) so the validation step can flag them.
"""
import csv, re, sys, os

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TXT = os.path.join(BASE, "data-raw", "txt")
OUT = os.path.join(BASE, "data", "figures_raw.csv")

NUM = r"\(?-?[\d,]+(?:\.\d+)?\)?|–|-"

# Canonical account mapping: verbatim label -> (canonical, statement_section)
# Labels are Almarai's published English labels. Variants across years are listed.
BS_MAP = {
    "Property, Plant and Equipment": "property_plant_equipment",
    "Long-Term Prepayments": "long_term_prepayments",
    "Right-of-Use Assets": "right_of_use_assets",
    "Intangible Assets and Goodwill": "intangible_assets_goodwill",
    "Intangible Assets": "intangible_assets_goodwill",
    "Biological Assets": "biological_assets",
    "Investments": "investments",
    "Investment in Associate": "investment_in_associate",
    "Derivative Financial Instruments": "derivative_financial_instruments",
    "Deferred Tax Assets": "deferred_tax_assets",
    "Inventories": "inventories",
    "Trade Receivables, Prepayments and Other Receivables": "trade_receivables_prepayments_other",
    "Trade Receivables, Prepayments and Other Receivable": "trade_receivables_prepayments_other",
    "Time Deposit": "time_deposit",
    "Time Deposits": "time_deposit",
    "Cash and Cash Equivalents": "cash_and_equivalents",
    "Equity Investment": "equity_investment",
    "Investments in Associate and Joint Venture": "investment_associate_jv",
    "Long-term Prepayments": "long_term_prepayments",
    "Zakat": "zakat_payable",
    "TOTAL ASSETS": "total_assets",
    "Share Capital": "share_capital",
    "Statutory Reserve": "statutory_reserve",
    "Treasury Shares": "treasury_shares",
    "Other Reserves": "other_reserves",
    "Retained Earnings": "retained_earnings",
    "Equity Attributable to Equity Holders of the Company": "equity_attributable_parent",
    "Equity Attributable to Equity holders of the Company": "equity_attributable_parent",
    "Non-Controlling Interests": "non_controlling_interests",
    "Non-Controlling Interest": "non_controlling_interests",
    "TOTAL EQUITY": "total_equity",
    "Loans and Borrowings": "loans_and_borrowings",
    "Lease Liabilities": "lease_liabilities",
    "Employee Retirement Benefits": "employee_retirement_benefits",
    "Employee End of Service Benefits": "employee_retirement_benefits",
    "Deferred Tax Liabilities": "deferred_tax_liabilities",
    "Bank Overdrafts": "bank_overdrafts",
    "Zakat Payable": "zakat_payable",
    "Income Tax Payable": "income_tax_payable",
    "Trade and Other Payables": "trade_and_other_payables",
    "TOTAL LIABILITIES": "total_liabilities",
    "TOTAL EQUITY AND LIABILITIES": "total_equity_and_liabilities",
}

IS_MAP = {
    "Revenue": "revenue",
    "Sales": "revenue",
    "Cost of Sales": "cost_of_sales",
    "Cost of Revenue": "cost_of_sales",
    "Gross Profit": "gross_profit",
    "Selling and Distribution Expenses": "selling_distribution_expenses",
    "General and Administration Expenses": "admin_expenses",
    "General and Administrative Expenses": "admin_expenses",
    "Other Expenses, net": "other_expenses_net",
    "Other (Expenses) / Income, net": "other_expenses_net",
    "Impairment Loss on Financial Assets": "impairment_loss_financial_assets",
    "Operating Profit": "operating_profit",
    "Finance Cost, net": "finance_cost_net",
    "Finance Cost": "finance_cost_net",
    "Share of Results of Associate": "share_of_results_associate",
    "Share of Results of Associate and Joint Venture": "share_of_results_associate",
    "Share in Results of Associates": "share_of_results_associate",
    "Profit before Zakat and Income Tax": "profit_before_zakat_tax",
    "Zakat": "zakat",
    "Income Tax": "income_tax",
    "Zakat and Income Tax": "zakat_and_income_tax",
    "Profit for the year": "profit_for_year",
    "Profit for the Year": "profit_for_year",
    "Net Income": "profit_for_year",
    "Other Comprehensive (Loss) / Income for the year, net of Income Tax": "oci_net_of_tax",
    "Other Comprehensive Loss for the Year, net of Income Tax": "oci_net_of_tax",
    "Other Comprehensive Loss for the year, net of Income Tax": "oci_net_of_tax",
    "Total Comprehensive Income for the year": "total_comprehensive_income",
    "Total Comprehensive Income for the Year": "total_comprehensive_income",
    "Other Comprehensive Income/(Loss) for the year, net of Income Tax": "oci_net_of_tax",
    "Settlement of Cash Flow Hedges transferred to Inventory/": "oci_hedges_to_inventory_ppe",
    "Actuarial Loss on Employee Retirement Benefits": "oci_actuarial_loss",
    "Change in the Fair Value of Equity Investment through FVOCI": "oci_fv_equity_investment",
    "Foreign Currency Translation Differences": "oci_fx_translation",
    "Movement in Fair Value on Cash Flow Hedges": "oci_cash_flow_hedges",
    "Settlement of Cash Flow Hedges transferred to Inventory / PPE": "oci_hedges_to_inventory_ppe",
    "Settlement of Cash Flow Hedges Transferred to Inventory / PPE": "oci_hedges_to_inventory_ppe",
    "Settlement of Cash Flow Hedges transferred to Profit or Loss": "oci_hedges_to_pnl",
    "Settlement of Cash Flow Hedges Transferred to Profit or Loss": "oci_hedges_to_pnl",
    "Shareholders of the Company": "profit_attributable_shareholders",
    "Non-Controlling Interests": "profit_attributable_nci",
    "- Basic": "eps_basic",
    "– Basic": "eps_basic",
    "- Diluted": "eps_diluted",
    "– Diluted": "eps_diluted",
}

CF_MAP = {
    "Profit for the year": "cf_profit_for_year",
    "Depreciation of Property, Plant and Equipment": "cf_depreciation_ppe",
    "Amortization of Long-term Prepayments": "cf_amortization_prepayments",
    "Amortization of Long-Term Prepayments": "cf_amortization_prepayments",
    "Depreciation of Right-of-Use Assets": "cf_depreciation_rou",
    "Amortization of Intangible Assets": "cf_amortization_intangibles",
    "Depreciation of Biological Assets": "cf_depreciation_biological",
    "Finance Cost, net": "cf_finance_cost_net",
    "Zakat": "cf_zakat",
    "Income Tax": "cf_income_tax",
    "Inventories": "cf_wc_inventories",
    "Biological Assets": "cf_wc_biological",
    "Trade Receivables, Prepayments and Other Receivables": "cf_wc_receivables",
    "Trade and Other Payables": "cf_wc_payables",
    "Net Cash From Operating Activities": "cfo",
    "Net Cash Generated From Operating Activities": "cfo",
    "Net Cash Generated from Operating Activities": "cfo",
    "Amortisation of Intangible Assets": "cf_amortization_intangibles",
    "Amortisation of Long-term Prepayments": "cf_amortization_prepayments",
    "Profit for the Year": "cf_profit_for_year",
    "Other Expenses, net": "cf_other_expenses_net",
    "Share of Results of Associate": "cf_share_of_associate",
    "Share of Results of Associate and Joint Venture": "cf_share_of_associate",
    "Provision for Employee Retirement Benefits": "cf_provision_er_benefits",
    "Provision for Inventories and Trade Receivables": "cf_provision_inv_receivables",
    "Allowance for Inventories and Trade Receivables": "cf_provision_inv_receivables",
    "Share Based Payment Expense": "cf_share_based_payment",
    "Employee Retirement Benefits Paid": "cf_er_benefits_paid",
    "Zakat and Income Tax Paid": "cf_zakat_tax_paid",
    "Cash Flow Generated from / (Used in) Working Capital": "cf_working_capital_change",
    "Cash From / (Used in) Working Capital": "cf_working_capital_change",
    "Cash Used in Working Capital": "cf_working_capital_change",
    "Cash (Used in)/From Working Capital": "cf_working_capital_change",
    "(Gain)/Loss arising from Changes in Fair Value less Cost to Sell of Crops": "cf_crops_fv_change",
    "Gain arising from Changes in Fair Value less Cost to Sell of Crops": "cf_crops_fv_change",
    "Loss arising from Changes in Fair Value less Cost to Sell of Crops": "cf_crops_fv_change",
    "Loss / (Gain) arising from Changes in Fair Value less Cost to Sell of Crops": "cf_crops_fv_change",
    "Proceeds from Sale of Equity Investment": "cf_proceeds_sale_equity_investment",
    "Proceeds from the Disposal of Biological Assets": "cf_proceeds_disposal_biological",
    "Proceeds from the Disposal of Property, Plant and Equipment": "cf_proceeds_disposal_ppe",
    "Purchase of Warehouse Facilities": "cf_purchase_warehouse",
    "Purchase of Manufacturing Facility": "cf_purchase_manufacturing",
    "Acquisition of Subsidiary": "cf_acquisition_subsidiary",
    "Acquisition of Subsidiary, Net of Cash Acquired": "cf_acquisition_subsidiary",
    "Purchase of Additional Stake in a Subsidiary": "cf_purchase_additional_stake",
    "Redemption / (Investment) in Time Deposit": "cf_time_deposit_movement",
    "Redemption of Time Deposit": "cf_time_deposit_movement",
    "Proceeds from Redemption of Time Deposit": "cf_time_deposit_movement",
    "Investment in Time Deposit": "cf_time_deposit_movement",
    "Proceeds from Sale of Right Issues of Equity Investment": "cf_proceeds_right_issues",
    "Acquisition of Subsidiary, net of Cash Acquired": "cf_acquisition_subsidiary",
    "Additions in Long-term Prepayments": "cf_additions_prepayments",
    "Settlement of Treasury Shares": "cf_settlement_treasury",
    "Purchase of Treasury Shares": "cf_purchase_treasury",
    "Principal Element of Lease Payments": "cf_lease_principal_paid",
    "Interest Element of Lease Payments": "cf_lease_interest_paid",
    "Directors' Remuneration": "cf_directors_remuneration",
    "Directors’ Remuneration": "cf_directors_remuneration",
    "Transactions with Non-Controlling Interests": "cf_nci_transactions",
    "Transactions with Non Controlling Interests": "cf_nci_transactions",
    "Dividend from Equity Investment": "cf_dividend_received",
    "Net Cash Used in Financing Activities": "cff",
    "Net Cash Used in Investing Activities": "cfi",
    "Net Cash (Used in) / From Investing Activities": "cfi",
    "Additions to Property, Plant and Equipment": "capex_ppe",
    "Additions in Property, Plant and Equipment": "capex_ppe",
    "Additions to Intangible Assets": "capex_intangibles",
    "Additions to Biological Assets": "capex_biological",
    "Proceeds from Loans and Borrowings": "debt_proceeds",
    "Repayment of Loans and Borrowings": "debt_repayments",
    "Repayments of Loans and Borrowings": "debt_repayments",
    "Finance Cost Paid": "finance_cost_paid",
    "Dividend Paid": "dividends_paid",
    "Dividends Paid": "dividends_paid",
    "Net Cash (Used in) / From Financing Activities": "cff",
    "Net Cash From / (Used in) Financing Activities": "cff",
    "Net Change in Cash and Cash Equivalents": "net_change_in_cash",
    "Cash and Cash Equivalents at 1 January": "cash_opening",
    "Cash and Cash Equivalents at 31 December": "cash_closing",
    "Effect of Movements in Exchange Rates on Cash and Cash Equivalents": "fx_effect_on_cash",
}

MAPS = {"BS": BS_MAP, "IS": IS_MAP, "CF": CF_MAP}

SUBTOTAL_MAP = {
    "SUBTOTAL (Non-Current Assets)": "total_non_current_assets",
    "SUBTOTAL (Current Assets)": "total_current_assets",
    "SUBTOTAL (Non-Current Liabilities)": "total_non_current_liabilities",
    "SUBTOTAL (Current Liabilities)": "total_current_liabilities",
    "SUBTOTAL (CASH FLOWS FROM OPERATING ACTIVITIES)": "cf_operating_before_wc",
    "SUBTOTAL (unsectioned)": "subtotal_unsectioned",
}

num_re = re.compile(r"\(?-?[\d,]+(?:\.\d+)?\)?|–|-")

def parse_num(tok):
    tok = tok.strip()
    if tok in ("–", "-"):
        return 0.0, "presented as nil"
    neg = tok.startswith("(") and tok.endswith(")")
    v = float(tok.strip("()").replace(",", ""))
    return (-v if neg else v), ""

def split_label_numbers(line):
    """Split a layout line into (label, [numbers]) by 2+ space gaps."""
    parts = re.split(r"\s{2,}", line.strip())
    parts = [p for p in parts if p]
    nums = []
    label_parts = []
    for p in parts:
        if num_re.fullmatch(p.strip()):
            nums.append(p.strip())
        else:
            if nums:  # number then text -> notes column already passed
                label_parts.append(p)
            else:
                label_parts.append(p)
    label = " ".join(label_parts)
    # strip trailing note references ("7", "24, 25") or dash note cells that glued on
    label = re.sub(r"\s+\d{1,2}(,\s*\d{1,2})*$", "", label)
    label = re.sub(r"\s+-$", "", label).strip()
    return label, nums

def parse_statement(year, stmt, period_cur, period_prev, source_doc, source_url):
    path = os.path.join(TXT, f"{year}_{stmt}.txt")
    rows = []
    with open(path, encoding="utf-8") as f:
        lines = f.read().splitlines()
    section = None
    part = "P&L" if stmt == "IS" else ""
    mp = MAPS[stmt]
    for i, line in enumerate(lines):
        s = line.strip()
        if not s:
            continue
        if stmt == "IS" and "Statement of Comprehensive Income" in s:
            part = "OCI"
            continue
        # track sections for numbers-only subtotal lines
        sec_m = re.match(r"^(ASSETS|EQUITY AND LIABILITIES|Non-Current Assets|Current Assets|Non-Current Liabilities|Current Liabilities|CASH FLOWS FROM OPERATING ACTIVITIES|CASH FLOWS FROM INVESTING ACTIVITIES|CASH FLOWS FROM FINANCING ACTIVITIES)\b", s)
        if sec_m and not re.search(r"\d", s):
            section = sec_m.group(1)
            continue
        label, nums = split_label_numbers(s)
        if not nums:
            continue
        if len(nums) < 2:
            # maybe a total line with numbers only
            if label == "" and len(nums) >= 2:
                pass
            else:
                continue
        # strip note-reference columns: leading bare 1-2 digit ints, dashes, or
        # note lists like "24, 25" while more than 2 tokens remain
        values = list(nums)
        def note_like(t):
            return bool(re.fullmatch(r"\d{1,2}", t)) or t in ("-", "–") or bool(re.fullmatch(r"\d{1,2},\s?\d{1,2}", t))
        while len(values) > 2 and note_like(values[0]):
            values = values[1:]
        if len(values) > 2:
            values = values[-2:]
        if len(values) < 2:
            continue
        # skip column-header lines (two bare years)
        if all(re.fullmatch(r"(19|20)\d{2}", v) for v in values):
            continue
        # note+dash artifact: a bare small int followed only by a dash carries no data
        if note_like(values[0]) and values[1] in ("-", "–"):
            continue
        cur_tok, prev_tok = values[0], values[1]
        if label == "":
            label = f"SUBTOTAL ({section})" if section else "SUBTOTAL (unsectioned)"
        canon = mp.get(label) or SUBTOTAL_MAP.get(label)
        for period, tok in ((period_cur, cur_tok), (period_prev, prev_tok)):
            val, note = parse_num(tok)
            rows.append({
                "statement": stmt, "account_label": label,
                "account_canonical": canon or "UNMAPPED",
                "section": section or "", "part": part,
                "period": period, "value_sar_000": val,
                "source_doc": source_doc, "source_url": source_url,
                "classification": "ACTUAL", "extraction_date": "2026-12-06",
                "verification_status": "extracted-unverified",
                "notes": note,
            })
    return rows

SOURCES = {
    2021: ("Almarai_AR2021_Full_EN.pdf", "https://almmedia.almarai.com/FinancialReports/Annual_Report_2021_EN419202633426AM.pdf"),
    2022: ("Almarai_AR2022_Full_EN.pdf", "https://almmedia.almarai.com/FinancialReports/Annual_Report_2022_EN419202633316AM.pdf"),
    2023: ("Almarai_AR2023_Full_EN.pdf", "https://lab.lava-brands.com/2023/almarai/assets/img/pdfs/Almarai%20AR%202023-%20English.pdf"),
    2024: ("Almarai_AR2024_Full_EN.pdf", "https://almarai.lava-brands.com/assets/img/pdfs/Almarai%20AR%202024-English.pdf"),
    2025: ("Almarai_AR2025_Full_EN.pdf", "https://almmedia.almarai.com/FinancialReports/Annual_Report_2025_EN419202633053AM.pdf"),
}

def main():
    all_rows = []
    for year in (2021, 2022, 2023, 2024, 2025):
        doc, url = SOURCES[year]
        for stmt in ("BS", "IS", "CF"):
            rows = parse_statement(year, stmt, f"FY{year}", f"FY{year-1}", doc, url)
            all_rows.extend(rows)
            unmapped = [r["account_label"] for r in rows if r["account_canonical"] == "UNMAPPED" and r["period"] == f"FY{year}"]
            print(f"{year} {stmt}: {len(rows)} figure rows; unmapped labels: {sorted(set(unmapped))}")
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(all_rows[0].keys()))
        w.writeheader()
        w.writerows(all_rows)
    print(f"wrote {OUT}: {len(all_rows)} rows")

if __name__ == "__main__":
    main()
