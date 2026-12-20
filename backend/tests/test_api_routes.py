"""Integration tests for SkillGraph API routes against the populated snapshot DB."""
from __future__ import annotations


def test_dashboard_and_pipeline_meta(client):
    ov = client.get("/api/dashboard/overview")
    assert ov.status_code == 200
    data = ov.json()
    assert len(data["kpis"]) == 5
    assert data["top_skills"]
    assert data["demand_trends"]
    assert data["role_distribution"]
    assert data["category_distribution"]
    assert "provenance" in data

    meta = client.get("/api/meta/pipeline")
    assert meta.status_code == 200
    assert "report" in meta.json()


def test_skills_endpoints(client):
    lst = client.get("/api/skills", params={"q": "python", "sort": "demand", "page_size": 10})
    assert lst.status_code == 200
    body = lst.json()
    assert body["total"] >= 1
    assert any(item["name"] == "Python" for item in body["items"])

    cats = client.get("/api/skills/categories")
    assert cats.status_code == 200
    assert len(cats.json()) >= 5

    trending = client.get("/api/skills/trending", params={"limit": 10})
    assert trending.status_code == 200
    tbody = trending.json()
    assert "counts" in tbody and "method" in tbody

    net = client.get("/api/skills/network", params={"min_mentions": 25, "max_nodes": 40})
    assert net.status_code == 200
    nbody = net.json()
    assert len(nbody["nodes"]) > 0
    assert len(nbody["links"]) > 0

    detail = client.get("/api/skills/python")
    assert detail.status_code == 200
    dbody = detail.json()
    assert dbody["name"] == "Python"
    assert dbody["history"]
    assert dbody["related"]

    missing = client.get("/api/skills/not-a-real-skill-xyz")
    assert missing.status_code == 404


def test_jobs_endpoints_and_jd_analyzer(client):
    flt = client.get("/api/jobs/filters")
    assert flt.status_code == 200
    assert flt.json()["roles"]

    jobs = client.get("/api/jobs", params={"skills": "Python,SQL", "page_size": 5})
    assert jobs.status_code == 200
    jbody = jobs.json()
    assert jbody["total"] > 0
    first_id = jbody["items"][0]["id"]

    detail = client.get(f"/api/jobs/{first_id}")
    assert detail.status_code == 200
    assert detail.json()["id"] == first_id
    assert client.get("/api/jobs/99999999").status_code == 404

    jd_text = (
        "Senior ML Engineer\n"
        "Requirements:\n"
        "- 4+ years of experience with Python, PyTorch, SQL, and Docker.\n"
        "- Bachelor's degree in Computer Science.\n"
        "Preferred:\n"
        "- Experience with Kubernetes and LangChain is a plus.\n"
    )
    analyzed = client.post("/api/jobs/analyze", json={"text": jd_text})
    assert analyzed.status_code == 200
    abody = analyzed.json()
    assert set(["Python", "PyTorch", "SQL", "Docker"]).issubset(set(abody["required_skills"]))
    assert "Kubernetes" in abody["preferred_skills"]


def test_forecast_endpoints(client):
    res = client.post("/api/forecast/skills", json={"skills": ["Python", "Docker"], "horizon": 6})
    assert res.status_code == 200
    body = res.json()
    assert body["horizon"] == 6
    assert len(body["results"]) == 2
    assert all(r["available"] and len(r["forecast"]) == 6 for r in body["results"])

    hist = client.get("/api/forecast/history", params={"skills": "Python,SQL"})
    assert hist.status_code == 200
    assert len(hist.json()["series"]) == 2

    models = client.get("/api/forecast/models")
    assert models.status_code == 200
    assert "metrics" in models.json()

    outlook = client.get("/api/forecast/outlook", params={"horizon": 6, "limit": 5})
    assert outlook.status_code == 200
    assert outlook.json()["n_forecast"] > 0


def test_career_recommendations_and_resume_endpoints(client):
    roles = client.get("/api/career/roles")
    assert roles.status_code == 200
    role_name = roles.json()[0]["name"]

    role_detail = client.get(f"/api/career/roles/{role_name}")
    assert role_detail.status_code == 200
    assert role_detail.json()["skill_profile"]

    clusters = client.get("/api/career/clusters")
    assert clusters.status_code == 200

    lp = client.post("/api/career/learning-path", json={"target_role": role_name, "current_skills": ["Python", "SQL"]})
    assert lp.status_code == 200
    assert lp.json()["role"] == role_name
    assert 0 <= lp.json()["coverage"] <= 100

    demo = client.post("/api/auth/demo").json()
    headers = {"Authorization": f"Bearer {demo['token']}"}
    rec = client.post(
        "/api/recommendations/generate",
        headers=headers,
        json={"skills": ["Python", "SQL"], "target_role": "Data Scientist", "save": True},
    )
    assert rec.status_code == 200
    rbody = rec.json()
    assert rbody["saved"] is True
    assert len(rbody["recommendations"]) > 0

    resume_text = (
        "Summary\nData Engineer with 4 years of professional experience building ETL pipelines.\n"
        "Skills: Python, SQL, PostgreSQL, Airflow, Spark, Docker, AWS\n"
        "Experience\nJan 2022 - Present: Data Engineer at Acme Corp\n"
        "Projects\nStreaming Lakehouse: Built real-time ingestion with Kafka and Spark.\n"
        "Education\nB.Tech in Computer Science\n"
    )
    ra = client.post("/api/resume/analyze", json={"text": resume_text, "target_role": "Data Engineer"})
    assert ra.status_code == 200
    rabody = ra.json()
    assert rabody["target_role"] == "Data Engineer"
    assert rabody["match_score"] > 0
    assert "Python" in rabody["matching_skills"]

    up = client.post(
        "/api/resume/upload",
        files={"file": ("resume.txt", resume_text.encode("utf-8"), "text/plain")},
        data={"target_role": "Data Engineer"},
    )
    assert up.status_code == 200
    assert up.json()["analysis_id"] > 0

    bad_type = client.post(
        "/api/resume/upload",
        files={"file": ("resume.exe", b"binary-content-here-0000000000000000000000000000", "application/octet-stream")},
    )
    assert bad_type.status_code == 415


def test_reports_export_formats(client):
    r_json = client.get("/api/reports/market", params={"format": "json"})
    assert r_json.status_code == 200
    assert r_json.json()["title"] == "SkillGraph Market Intelligence Report"

    r_md = client.get("/api/reports/market", params={"format": "md"})
    assert r_md.status_code == 200
    assert "# SkillGraph Market Intelligence Report" in r_md.text

    r_csv = client.get("/api/reports/market", params={"format": "csv"})
    assert r_csv.status_code == 200
    assert r_csv.text.splitlines()[0].startswith("skill,category,total_mentions")
