# NEXUS FP&A — Final Delivery Report (v0.7, 2026-12-06)

1. **Company selected:** Almarai Company, Tadawul 2280, Main Market, Food & Beverages, FY end 31 Dec, KPMG audit.
2. **Why:** deepest published data of the candidate list — 20+ years of annual reports, FY2025 report already out,
   segment/geographic/capex/debt detail, plus Saudi Exchange summaries for cross-verification.
3. **Sources:** 17 documents registered with URLs and fetch log (AR 2021–2025 full PDFs, AR2025 chapter PDFs,
   Q1/H1/9M-2026 interim statements, 2026 earnings presentations).
4. **Historical periods:** FY2021–FY2025 full audited statements + 9M-2026 interims (+ comparatives).
5. **Figures extracted:** 1,178 rows (all sources), 721 resolved cells.
6. **Verified:** 436 cells cross-source verified; 264 single-source; 21 restated (documented, later presentation used).
7. **Unavailable (marked, not invented):** monthly data, price/volume/mix split, cost-by-nature detail,
   customer concentration, covenants, maintenance-vs-growth capex, project NPV/IRR inputs, budget targets,
   departmental data.
8. **Balance tests:** 50/50 PASS (equation, cash walk, subtotals, build-ups, attribution, BS-CF cash tie).
9. **Financial analysis:** revenue CAGR 8.6% (FY21–25) to SAR 22.06bn; NI SAR 2.46bn; margins stable
   (GM ~31–32%, EBITDA ~25%); FY2025 ROE 12.5%, ROIC 9.3%.
10. **Profitability:** segment margins computed from Note 33; Other Activities loss narrowed to SAR -23m.
11. **Working capital:** CCC ~81 days; DIO ~141; DSO ~42; DPO ~102; NWC and funding need computed.
12. **Cash flow:** FY2025 CFO SAR 5.46bn, FCF ~SAR 36m (capex peak SAR 5.43bn); 9M-2026 CFO SAR 3.48bn, FCF ~SAR -30m.
13. **Budget:** FY2027 draft budget built driver-based; marked DRAFT/UNAPPROVED (no client authority).
14. **Forecasts:** FY2026 run-rate revenue ~SAR 24.2bn (+9.7% on 9M actuals); 12/18/24/36-month horizons;
    accuracy metrics pending actuals (stated).
15. **Scenarios:** Base/Optimistic/Pessimistic/Stress/Management-placeholder with documented deltas; stress shows
    profitable-but-cash-negative without funding action.
16. **Key risks:** funding rollover, EGP translation + 25% Egypt overdraft, inventory-heavy CCC, capex execution,
    margin drift, forecasting limits.
17. **Improvement opportunities:** WC release (~SAR 383m per 10 DIO days, ESTIMATE), funding term-out,
    Egypt funding fix, capex stage gates, category scale-or-exit.
18. **Recommendations:** 6-item transformation plan with owners, deadlines, ESTIMATE-classified impacts.
19. **Expected results:** cash release ~SAR 600m+ potential; FCF restored to ~SAR 1–1.5bn at normalized capex
    (all ESTIMATE, bases stated).
20. **Technical tests:** 6/6 pytest acceptance tests pass; CI workflow rebuilds DB and runs tests on push.
21. **Files delivered:** 01 PDF; 02–18 XLSX (17 files); 19, 21 PDF; 20 PPTX; platform (FastAPI + dashboard +
    Dockerfile + CI); this report; QC report.
22. **Known limitations:** React/TS frontend pending (working dashboard ships instead); notes-level detail
    (aging, maturity ladder) extractable on request; Docker build untested here; no v1.0.0 tag — acceptance
    criteria beyond this phase (full platform features: RBAC, MFA, multi-company, Arabic RTL UI) are not yet met.
