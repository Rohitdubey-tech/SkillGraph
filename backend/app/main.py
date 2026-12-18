"""SkillGraph API."""
from __future__ import annotations

import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import inspect

from app.database.session import Base, engine
from app.routes import auth, career, dashboard, forecast, jobs, reports, skills

log = logging.getLogger("skillgraph")

app = FastAPI(title="SkillGraph API", version="1.0.0",
              description="AI-powered job market & future skills intelligence.",
              docs_url="/api/docs", openapi_url="/api/openapi.json", redoc_url=None)
app.add_middleware(GZipMiddleware, minimum_size=1000)
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

for r in (auth.router, auth.profile_router, dashboard.router, jobs.router, skills.router, forecast.router,
          career.router, reports.router):
    app.include_router(r)


@app.on_event("startup")
def _startup():
    Base.metadata.create_all(engine)  # no-op when the pipeline already built the schema
    if "skills" not in inspect(engine).get_table_names():
        log.warning("Database is empty - run `python -m ml.pipeline` first.")


@app.exception_handler(RequestValidationError)
async def _validation(_: Request, exc: RequestValidationError):
    first = exc.errors()[0] if exc.errors() else {}
    loc = ".".join(str(x) for x in first.get("loc", []) if x != "body")
    return JSONResponse(status_code=422, content={"detail": f"{loc}: {first.get('msg', 'invalid input')}".strip(": "),
                                                  "errors": exc.errors()})


@app.exception_handler(Exception)
async def _unhandled(_: Request, exc: Exception):
    log.exception("unhandled error", exc_info=exc)
    return JSONResponse(status_code=500, content={"detail": "Internal server error"})


@app.get("/api/health")
def health():
    from sqlalchemy import func, select

    from app.database.session import SessionLocal
    from app.models import JobPosting
    with SessionLocal() as db:
        n = db.scalar(select(func.count(JobPosting.id)))
    return {"status": "ok", "postings": n, "database": engine.dialect.name}
