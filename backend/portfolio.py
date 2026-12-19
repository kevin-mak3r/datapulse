"""Public, sample-only demonstration with an isolated PostgreSQL transaction."""

import csv
import os
from pathlib import Path
from threading import Lock
from time import monotonic

import sqlalchemy as s
from fastapi import FastAPI, HTTPException, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import FileResponse, Response

from analytics_service import group, render
from db import engine
from schema_v1 import orgs
from worker import clean, fields, persist

if os.getenv("PORTFOLIO_DEMO") != "1":
    raise RuntimeError("This entry point requires PORTFOLIO_DEMO=1")

assets = Path(__file__).with_name("portfolio")
sample = (assets / "ventas.csv").read_bytes()
gate = Lock()
next_import = 0.0
app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)


@app.middleware("http")
async def secure_headers(request, call_next):
    response = await call_next(request)
    response.headers["Content-Security-Policy"] = (
        "default-src 'none'; script-src 'self'; style-src 'self'; "
        "connect-src 'self'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'"
    )
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "no-referrer"
    return response


@app.get("/")
def home():
    return FileResponse(assets / "index.html")


@app.get("/demo.css")
def stylesheet():
    return FileResponse(assets / "demo.css", media_type="text/css")


@app.get("/demo.js")
def javascript():
    return FileResponse(assets / "demo.js", media_type="text/javascript")


@app.get("/ventas.csv")
def download_sample():
    return Response(sample, media_type="text/csv", headers={
        "Content-Disposition": "attachment; filename=ventas.csv"
    })


@app.get("/api/health")
def health():
    with engine.connect() as connection:
        connection.execute(s.text("select 1"))
    return {"postgres": True}


def import_sales():
    global next_import
    if not gate.acquire(blocking=False):
        raise HTTPException(429, "Hay una importación en curso. Intenta en unos segundos.")
    try:
        now = monotonic()
        if now < next_import:
            raise HTTPException(429, "Espera unos segundos entre importaciones.")
        next_import = now + 3
        reader = csv.DictReader(sample.decode("utf-8-sig").splitlines())
        rows = list(reader)
        if reader.fieldnames != fields or not rows or any(clean(row, 10) for row in rows):
            raise RuntimeError("Invalid demo fixture")
        with engine.connect() as connection, connection.begin() as transaction:
            connection.execute(s.text("SET LOCAL statement_timeout = '5s'"))
            org = connection.scalar(
                orgs.insert().values(name="Andes Retail · Demo").returning(orgs.c.id)
            )
            persist(connection, org, rows)
            monthly = connection.execute(group(connection, org, {}, "month")).all()
            report = render(
                [["Mes", "Ingresos PEN"], *[(row.name, row.income) for row in monthly]],
                "csv",
            ).decode("utf-8-sig")
            transaction.rollback()
        return {
            "sales": sum(row.tickets for row in monthly),
            "total": str(sum(row.income for row in monthly)),
            "report": report,
        }
    finally:
        gate.release()


@app.post("/api/demo/import")
async def import_sample(request: Request):
    if request.headers.get("content-type") != "text/csv":
        raise HTTPException(415, "Selecciona el CSV de ejemplo.")
    raw = bytearray()
    async for chunk in request.stream():
        if len(raw) + len(chunk) > len(sample):
            raise HTTPException(413, "El archivo excede el tamaño de la muestra.")
        raw.extend(chunk)
    if raw != sample:
        raise HTTPException(400, "La demo pública solo procesa el archivo de ejemplo.")
    return await run_in_threadpool(import_sales)
