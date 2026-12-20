# SkillGraph — Job Market & Future Skills Intelligence

An end-to-end AI job-market intelligence platform built with **FastAPI + SQLAlchemy**, **React / TypeScript / Tailwind CSS / Recharts / D3**, and a **Python ML & NLP layer** for skill extraction, emerging-technology detection, co-occurrence graph analytics, role clustering, time-series demand forecasting with SHAP explainability, and semantic resume–job matching.

---

## Screenshots

### Landing Page & Live Hero Graph
![SkillGraph Landing Page](docs/screenshots/landing.png)

### Market Intelligence Overview Dashboard
![SkillGraph Dashboard](docs/screenshots/dashboard.png)

### Emerging Skills & Domain Momentum Radar
![SkillGraph Emerging Skills](docs/screenshots/emerging.png)

### Skill Co-occurrence Network (D3 Force-Directed Graph)
![SkillGraph Network Graph](docs/screenshots/network.png)

### Demand Forecasting & SHAP Explainability
![SkillGraph Future Predictions](docs/screenshots/forecast.png)

### Skill Gap & Semantic Resume Analyzer
![SkillGraph Skill Gap Analyzer](docs/screenshots/gap-analyzer.png)

---

## Key Features

- **Market Overview & KPIs (`/app`)**: Tracks total postings analyzed, active skills, emerging technologies, fastest-growing skill, monthly skill demand trends, role/category distributions, and salary-premium associations.
- **Job Market Explorer & JD Analyzer (`/app/jobs`)**: Search and filter postings by role, company, location, industry, experience level, remote status, and required skills—or paste any job description to extract skills, required vs. preferred classification, experience, and education in real time.
- **Skills Intelligence Directory & Detail (`/app/skills`, `/app/skills/:slug`)**: Browse 174 canonical taxonomy skills with demand/growth scores, historical share sparklines, O\*NET benchmarks, salary premium estimates (ridge regression on log salary with 95% bootstrap CIs), co-occurring skills, and learning sequence prerequisites.
- **Emerging Skills Radar (`/app/emerging`)**: Statistical trajectory classification (`Emerging`, `Growing`, `Core`, `Stable`, `Declining`) using 6-month window growth, OLS log-share trend slopes with p-values, and role/industry breadth.
- **SkillGraph Co-occurrence Network (`/app/network`)**: Interactive D3 force-directed graph built from job-description co-mentions (NPMI, Jaccard, lift, backbone filtering, NetworkX PageRank, and greedy-modularity communities).
- **Future Predictions (`/app/forecast`)**: 1–12 month demand forecasting comparing **XGBoost**, **Random Forest**, **Linear Regression**, **ARIMA(1,1,0)**, and **Naive** persistence baselines on rolling-origin backtests, complete with 80% prediction intervals from backtest residuals and SHAP feature explanations.
- **Career Paths & Learning Roadmaps (`/app/careers`)**: K-Means role clustering (`k=9`), required/optional skill profiles validated against O\*NET, and prerequisite-ordered learning paths.
- **Skill Gap & Resume Analyzer (`/app/gap`)**: Upload `.pdf`, `.docx`, or `.txt` resumes (or paste text) for NLP skill extraction, role compatibility scoring (required/optional coverage + `all-MiniLM-L6-v2` semantic centroid similarity), matching job postings, and prioritized project recommendations.
- **AI Assistant & Market Reports (`/app/assistant`, `/app/reports`)**: Interactive career/market Q&A and downloadable market intelligence reports in **JSON**, **Markdown**, and **CSV** formats.

---

## Tech Stack

| Layer | Technologies |
|---|---|
| **Frontend** | React 18, TypeScript, Vite, Tailwind CSS v4, Recharts, D3 v7, Framer Motion, Lucide Icons |
| **Backend** | FastAPI, SQLAlchemy 2, Pydantic v2, PBKDF2-SHA256 auth + HMAC-signed bearer tokens, PyPDF, python-docx |
| **ML / NLP** | spaCy (`en_core_web_sm`), Sentence Transformers (`all-MiniLM-L6-v2` with TF-IDF + TruncatedSVD LSA fallback), XGBoost, scikit-learn, statsmodels, SHAP, NetworkX, pandas, SciPy |
| **Database** | SQLite (`backend/skillgraph.db` locally) or PostgreSQL + pgvector (`docker-compose.yml`) |
| **Testing** | Pytest + FastAPI `TestClient` (isolated SQLite snapshot fixtures) |

---

## Project Structure

```text
skillgraph/
├── backend/
│   ├── app/
│   │   ├── database/        # SQLAlchemy engine & session setup
│   │   ├── models/          # ORM entities (skills, postings, forecasts, users, etc.)
│   │   ├── routes/          # auth, dashboard, jobs, skills, forecast, career, reports
│   │   ├── schemas/         # Pydantic request/response schemas
│   │   ├── services/        # Auth, intelligence/resume matching, query helpers, artifact loaders
│   │   └── main.py          # FastAPI entrypoint (/api/docs, /api/health)
│   ├── tests/               # Pytest suite (API integration, auth/profile, ML unit tests)
│   └── Dockerfile
├── frontend/
│   ├── src/
│   │   ├── charts/          # Recharts & custom sparkline/bar components
│   │   ├── components/      # Layout, SkillPicker, Logo, UI primitives
│   │   ├── hooks/           # Auth & API hooks
│   │   ├── pages/           # 14 application views
│   │   └── visualizations/  # D3 HeroNetwork & SkillNetwork graphs
│   ├── package.json
│   └── Dockerfile
├── ml/
│   ├── analytics/           # Demand/emerging classification, co-occurrence network, careers, salary
│   ├── clustering/          # K-Means role clustering
│   ├── datasets/            # Synthetic generator, loaders, O*NET 31.1 mapper & raw CSV
│   ├── feature_engineering/ # Scale-free log-ratio time-series features
│   ├── forecasting/         # XGBoost, RF, Linear, ARIMA, Naive backtesting + SHAP
│   ├── nlp/                 # Taxonomy, rule/context extractor, embeddings, keyword discovery
│   ├── preprocessing/       # Text cleaning & sentence splitting
│   ├── saved_models/        # Pipeline JSON reports & trained artifacts
│   ├── config.py
│   └── pipeline.py          # End-to-end pipeline builder & DB populator
├── docs/screenshots/        # Application UI screenshots
├── docker-compose.yml
├── pytest.ini
└── requirements.txt
```

---

## Data Provenance & O\*NET Reference

- **Postings Corpus**: When no external postings CSV is placed in `ml/datasets/raw/`, the pipeline generates a **clearly labelled synthetic corpus** (`source=synthetic-demo-v1`, `is_synthetic=true`, badged in the UI and reports). To analyze real market data, drop a Kaggle-style `postings*.csv` (`title`, `company`, `location`, `description`, `date` columns), O\*NET `Technology Skills.txt`, or ESCO `skills_en.csv` into `ml/datasets/raw/` and re-run `python -m ml.pipeline`.
- **Reference Data — O\*NET 31.1 (Real)**: `ml/datasets/raw/onet_software_skills.csv` contains 31,821 occupation–software rows across 923 occupations from the [O\*NET 31.1 Software Skills database](https://www.onetcenter.org/dl_files/database/db_31_1_csv/software_skills.csv). `ml/datasets/onet.py` maps 176 of its 8,753 software examples onto 110 SkillGraph skills for extra extraction aliases, per-skill O\*NET benchmarks, and role profile validation (it never feeds demand, trend, or forecast figures).

> Includes information from the O\*NET 31.1 Database by the U.S. Department of Labor, Employment and Training Administration (USDOL/ETA), used under the CC BY 4.0 license. Modified by SkillGraph; USDOL/ETA has not approved, endorsed or tested these modifications. O\*NET® is a trademark of USDOL/ETA.

---

## Model Benchmark Summary

Measured on the synthetic corpus (**6,328** postings, Jan 2024–Nov 2026, **162** active skills, **69,049** job–skill links):

- **Skill Extraction** (evaluated against generator labels, not human-annotated): F1 `0.9984` (precision `0.9987`, recall `0.9981`), required/preferred accuracy `0.9888`.
- **Demand Forecasting** (3-month rolling share, rolling-origin backtest over 154 skills, horizon capped at 12 months, 80% prediction intervals):
  - **XGBoost**: RMSE `1.315` pp, MAE `0.958` pp
  - **Random Forest**: RMSE `1.346` pp, MAE `0.975` pp
  - **Naive (persistence)**: RMSE `1.456` pp, MAE `1.064` pp
  - **ARIMA(1,1,0)**: RMSE `1.469` pp, MAE `1.072` pp
  - **Linear Regression**: RMSE `2.248` pp, MAE `1.285` pp
- **Role Clustering**: K-Means (`k=9`), silhouette `0.278`, ARI vs. posted roles `0.939`, purity `0.958`.

---

## Getting Started

### 1. Local Setup

```bash
# Python environment & NLP model
python3.12 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python -m spacy download en_core_web_sm

# Build ML artifacts and populate SQLite database (~1–2 min; wipes & rebuilds DB)
PYTHONPATH=. .venv/bin/python -m ml.pipeline

# Start FastAPI backend (http://localhost:8020, Swagger at /api/docs)
cd backend && ../.venv/bin/python -m uvicorn app.main:app --port 8020
```

In a second terminal, start the frontend:

```bash
cd frontend
npm install
npm run dev   # http://localhost:5200 (proxies /api -> localhost:8020)
```

SQLite (`backend/skillgraph.db`) is used by default; set `DATABASE_URL` to use PostgreSQL.

### 2. Docker Compose

```bash
docker compose up -d db
docker compose run --rm api python -m ml.pipeline
docker compose up --build
```

---

## Running Tests & Checks

```bash
# Backend API + ML unit/integration tests (isolated temporary DB snapshot)
.venv/bin/pytest -v

# Frontend TypeScript check & production bundle
cd frontend && npm run typecheck && npm run build
```
