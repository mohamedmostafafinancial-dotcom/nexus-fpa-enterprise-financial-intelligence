"""NEXUS FP&A API - serves the resolved financial database with source traceability."""
import os, sqlite3
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB = os.path.join(BASE, "data", "nexus_fpa.db")

app = FastAPI(title="NEXUS FP&A - Enterprise Financial Intelligence",
              description="Independent analysis of Almarai (Tadawul 2280) published data. "
                          "Every figure is classified and source-traceable.")

def db():
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    return con

@app.get("/api/health")
def health():
    return {"status": "ok", "db": os.path.exists(DB)}

@app.get("/api/figures")
def figures(statement: str = Query(None), period: str = Query(None), canonical: str = Query(None)):
    q = "SELECT * FROM figures_resolved WHERE 1=1"
    args = []
    if statement: q += " AND statement=?"; args.append(statement)
    if period: q += " AND period=?"; args.append(period)
    if canonical: q += " AND account_canonical=?"; args.append(canonical)
    q += " LIMIT 500"
    con = db()
    rows = [dict(r) for r in con.execute(q, args).fetchall()]
    con.close()
    return {"count": len(rows), "figures": rows}

@app.get("/api/kpis")
def kpis():
    import csv
    path = os.path.join(BASE, "data", "analysis.csv")
    with open(path) as f:
        rows = list(csv.DictReader(f))
    return {"count": len(rows), "kpis": rows}

@app.get("/api/segments")
def segments():
    import csv
    with open(os.path.join(BASE, "data", "segments.csv")) as f:
        rows = list(csv.DictReader(f))
    return {"count": len(rows), "segments": rows}

@app.get("/api/validation")
def validation():
    import csv
    with open(os.path.join(BASE, "data", "validation_results.csv")) as f:
        rows = list(csv.DictReader(f))
    summary = {}
    for r in rows:
        summary[r["status"]] = summary.get(r["status"], 0) + 1
    return {"summary": summary, "results": rows}

@app.get("/api/trace/{canonical}")
def trace(canonical: str, period: str = Query("FY2025")):
    """Source traceability: every extracted value for an account/period with its source."""
    con = db()
    rows = [dict(r) for r in con.execute(
        "SELECT account_label, period, value_sar_000, source_doc, source_url, classification "
        "FROM figures_raw WHERE account_canonical=? AND period=? ORDER BY source_doc",
        (canonical, period)).fetchall()]
    con.close()
    if not rows:
        raise HTTPException(404, f"no figures for {canonical} in {period}")
    return {"canonical": canonical, "period": period, "sources": rows}

STATIC = os.path.join(BASE, "app", "static")
if os.path.isdir(STATIC):
    app.mount("/", StaticFiles(directory=STATIC, html=True), name="static")
