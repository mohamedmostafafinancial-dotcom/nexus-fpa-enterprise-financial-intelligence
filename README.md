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

v0.8 — delivery-complete for phase 1: all 21 charter deliverables exist in `reports/`,
6/6 acceptance tests pass (`pytest tests/`), QC and delivery reports are at repo root.
Not tagged v1.0.0: full-platform acceptance criteria (React/TypeScript frontend,
RBAC, MFA, multi-company) are not yet met — the current UI is a working dashboard
served by the API. Docker build untested in this environment; CI exercises the same
steps on push. See `FINAL_QUALITY_CONTROL_REPORT.md` and `FINAL_DELIVERY_REPORT.md`.
