# NEXUS FP&A — Final Quality Control Report

Date: 2026-12-06. Scope: everything in this repository at v0.7.

## Data verification
- 1,178 figure rows extracted from 5 annual reports (FY2021–FY2025) into `data/figures_raw.csv`,
  each with statement, account, period, value, source document and URL.
- 721 resolved cells: 436 verified across two independent publications (annual report + next year's
  comparatives), 264 single-source, 21 restated cells (later presentation used, both values kept).
- 9M-2026 interim statements (image-only pages): transcribed and tie-out verified
  (A=L+E exact; cash walk exact; P&L subtotals exact). Status label: image-extracted-agent-reviewed-ties.
- OCR not used. No figure was invented; gaps are marked UNAVAILABLE with reasons.

## Validation results (`data/validation_results.csv`)
- 50/50 equation checks PASS: assets = liabilities + equity (5 years), stated E+L = assets,
  section subtotals, gross profit build-up, operating profit build-up, PBT build-up, net income
  build-up, profit attribution, net change = CFO+CFI+CFF, opening + movement + FX = closing cash,
  CF closing cash = BS cash.
- 24 REVIEW items: all are genuine cross-source restatements/reclassifications, disclosed with both
  values (largest: FY2021 working-capital presentation change in AR2022 comparatives; FY2024 OCI
  hedge-settlement reclass in AR2025 comparatives, SAR 34.4m).
- 0 FAIL. 1 UNAVAILABLE (DSCR FY2021: repayment lines not in that year's format).

## Analysis checks
- All ratios carry formula + inputs + period; EBITDA is DERIVED (operating profit + D&A per cash flow),
  labeled as such everywhere.
- Risk register claims re-verified against computed values (two early claims corrected: FY2021 gross
  margin 31.9% not 32.2%; S&D ratio improved, not rising).
- Forward model: balance check = 0 for FY2026–28; every assumption listed (A1–A14) with basis and
  classification; budget marked DRAFT/UNAPPROVED; Management scenario marked placeholder, not guidance.

## Software tests
- `pytest tests/`: 6/6 PASS (health, published-value integrity, accounting equation via API for 5 years,
  traceability endpoint, validation summary, dashboard serving).
- Dockerfile and GitHub Actions CI written; Docker build NOT executed in this environment
  (no Docker daemon) — honestly untested; CI will exercise the same steps on push.

## Known gaps (not hidden)
- React/TypeScript frontend: current UI is a served dashboard (app/static) over the real API;
  a full React client is future work, tracked below.
- Deliverables 03/04/05/06/07/08/09/10/11/12/13/14/15/16/17/18 exist as xlsx; 01/19/21 as PDF; 20 as pptx.
- Receivables aging, loans maturity note, employee counts: extractable from notes on request; not yet
  loaded as structured data.
- No monthly data exists publicly; monthly/weekly phasing is labeled assumption.
