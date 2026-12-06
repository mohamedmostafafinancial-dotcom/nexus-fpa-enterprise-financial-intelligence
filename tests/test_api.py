import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_health():
    r = client.get("/api/health")
    assert r.status_code == 200 and r.json()["status"] == "ok"

def test_fy2025_revenue_is_published_actual():
    r = client.get("/api/figures", params={"statement": "IS", "period": "FY2025", "canonical": "revenue"})
    vals = [f["value_sar_000"] for f in r.json()["figures"] if f["part"] == "P&L"]
    assert vals == [22064876.0]
    assert r.json()["figures"][0]["classification"] == "ACTUAL"

def test_accounting_equation_all_years():
    for y in ("FY2021", "FY2022", "FY2023", "FY2024", "FY2025"):
        def v(canon):
            r = client.get("/api/figures", params={"statement": "BS", "period": y, "canonical": canon})
            return sum(f["value_sar_000"] for f in r.json()["figures"])
        assert abs(v("total_assets") - v("total_liabilities") - v("total_equity")) < 0.5, y

def test_trace_endpoint_gives_sources():
    # FY2024 revenue was extracted from both AR2024 and the AR2025 comparatives
    r = client.get("/api/trace/revenue", params={"period": "FY2024"})
    assert r.status_code == 200
    srcs = r.json()["sources"]
    assert len(srcs) >= 2
    assert all(s["source_url"].startswith("http") for s in srcs)
    assert all(s["value_sar_000"] == 20979512.0 for s in srcs)

def test_validation_summary_passes():
    r = client.get("/api/validation")
    s = r.json()["summary"]
    assert s.get("FAIL", 0) == 0
    assert s["PASS"] >= 45

def test_dashboard_served():
    r = client.get("/")
    assert r.status_code == 200 and "NEXUS" in r.text
