# NEXUS FP&A — Enterprise Financial Intelligence

Real-client financial planning, analysis & transformation platform built on the
**publicly published financial data** of a real Saudi listed company.

**Client (analysis subject):** Almarai Company (Tadawul: 2280) — see
[CLIENT_SELECTION_REPORT.md](CLIENT_SELECTION_REPORT.md).

## Ground rules (from the project charter)

1. No invented financial or operational figures. Every number is ACTUAL (published),
   DERIVED (computed from actuals, formula shown), FORECAST, ESTIMATE, MANAGEMENT
   ASSUMPTION, UNVERIFIED, or UNAVAILABLE — classified and source-traceable.
2. Independent analysis of public data only. No engagement with Almarai is claimed.
3. No v1.0.0 release before acceptance tests pass.
4. Nothing is merged with Alfa or FINEXIS; this repository is built from scratch.

## Layout

- `data-raw/` — downloaded source documents (PDFs, HTML snapshots) with fetch log
- `data/` — structured financial database (CSV/SQLite) with source traceability per figure
- `docs/` — reports and methodology
- `src/` — extraction, validation and analysis engines
- `tests/` — acceptance and validation tests
- `reports/` — generated deliverables

## Status

v0.1 — client selection complete; data collection in progress. See
`CLIENT_SELECTION_REPORT.md` and `reports/` for honest status. Nothing here is yet a
finished deliverable.
