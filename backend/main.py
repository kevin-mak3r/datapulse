import hashlib
import json
import logging
import os
import secrets
import time
from datetime import UTC, date, datetime, timedelta
from typing import Literal

import sqlalchemy as s
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from fastapi import (
    APIRouter,
    Depends,
    FastAPI,
    HTTPException,
    Request,
    Response,
    UploadFile,
)
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, EmailStr, Field
from redis import Redis

from analytics_service import forecast, query, render, summary
from db import engine, queue
from schema_v1 import (
    audit,
    catalog,
    errors,
    files,
    forecasts,
    items,
    jobs,
    members,
    orgs,
    reports,
    rules,
    runs,
    sales,
    sessions,
    users,
)
from worker import fields, frames

app = FastAPI(title="DataPulse", version="1.0")
api = APIRouter(prefix="/api")
origin = os.getenv("WEB_ORIGIN", "http://localhost:3066")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[origin],
    allow_credentials=True,
    allow_methods=["GET", "POST", "DELETE", "PATCH"],
    allow_headers=["Content-Type"],
)
ph = PasswordHasher()
cache = Redis.from_url(queue.conf.broker_url)


def check(ok, msg="Acceso denegado", code=403):
    if not ok:
        raise HTTPException(code, msg)


@app.middleware("http")
async def secure(req: Request, call_next):
    if req.method not in ("GET", "OPTIONS") and req.headers.get("origin", origin) != origin:
        return JSONResponse({"detail": "Origen rechazado"}, 403)
    if int(req.headers.get("content-length", "0")) > maxsize + 65536:
        return JSONResponse({"detail": "Archivo demasiado grande"}, 413)
    res = await call_next(req)
    res.headers["Cache-Control"] = "no-store"
    res.headers["X-Content-Type-Options"] = "nosniff"
    logging.getLogger("uvicorn.error").info(
        json.dumps(dict(method=req.method, status=res.status_code))
    )
    return res


@app.exception_handler(s.exc.IntegrityError)
def conflict(req, e):
    return JSONResponse({"detail": "Dato repetido o en uso"}, 409)


@app.exception_handler(Exception)
def failure(req, e):
    return JSONResponse({"detail": "Error interno del servicio"}, 500)


def conn():
    with engine.begin() as c:
        yield c


DB = Depends(conn, scope="function")


def digest(v):
    return hashlib.sha256(v.encode()).hexdigest()


def auth(request: Request, c=DB):
    u = (
        c.execute(
            s.select(
                sessions.c.uid,
                sessions.c.org,
                members.c.role,
                users.c.email,
                orgs.c.name,
            )
            .select_from(
                sessions.join(
                    members,
                    s.and_(members.c.org == sessions.c.org, members.c.uid == sessions.c.uid),
                )
                .join(users, users.c.id == sessions.c.uid)
                .join(orgs, orgs.c.id == sessions.c.org)
            )
            .where(
                sessions.c.token == digest(request.cookies.get("dp", "")),
                sessions.c.expires > s.func.now(),
            )
        )
        .mappings()
        .first()
    )
    check(u, "Inicia sesión", 401)
    if request.method != "GET":
        check(
            u.role != "lector"
            or request.url.path in ["/api/logout", "/api/report", "/api/forecast", "/api/switch"]
        )
        c.execute(
            audit.insert().values(
                org=u.org,
                uid=u.uid,
                action=request.method + " " + request.url.path[:145],
            )
        )
    return u


U = Depends(auth)


class Login(BaseModel):
    email: EmailStr
    password: str = Field(min_length=10, max_length=128)
    name: str = Field(default="Mi empresa", min_length=2, max_length=100)


def create(c, x):
    uid = c.scalar(
        users.insert()
        .values(email=x.email.lower(), password=ph.hash(x.password))
        .returning(users.c.id)
    )
    o = c.scalar(orgs.insert().values(name=x.name).returning(orgs.c.id))
    c.execute(members.insert().values(org=o, uid=uid, role="admin"))
    c.execute(rules.insert().values(org=o, name="max_units", limit_value=1000000))
    return o


@api.get("/health")
def health(c=DB):
    return {"postgres": c.scalar(s.text("select 1")), "redis": cache.ping()}


@api.post("/login")
@api.post("/register")
def login(x: Login, request: Request, response: Response, c=DB):
    key = f"dp:login:{request.client.host}:{int(time.time()) // 60}"
    check(cache.incr(key) <= 25, "Demasiados intentos", 429)
    cache.expire(key, 65)
    if request.url.path.endswith("register"):
        create(c, x)
    row = c.execute(
        s.select(users, members.c.org)
        .join(members)
        .where(users.c.email == x.email.lower())
        .order_by(members.c.id)
    ).first()
    try:
        check(row and ph.verify(row.password, x.password), "Credenciales incorrectas", 401)
    except VerifyMismatchError:
        raise HTTPException(401, "Credenciales incorrectas")
    token = secrets.token_urlsafe(48)
    c.execute(
        sessions.insert().values(
            uid=row.id,
            org=row.org,
            token=digest(token),
            expires=datetime.now(UTC) + timedelta(hours=8),
        )
    )
    response.set_cookie(
        "dp",
        token,
        httponly=True,
        samesite="strict",
        secure=origin.startswith("https"),
        max_age=28800,
        path="/api",
    )
    return True


@api.post("/logout")
def logout(response: Response, request: Request, u=U, c=DB):
    c.execute(sessions.delete().where(sessions.c.token == digest(request.cookies["dp"])))
    response.delete_cookie("dp", path="/api")
    return True


def rows(c, q):
    return [dict(r) for r in c.execute(q).mappings()]


@api.get("/me")
def me(u=U, c=DB):
    return dict(
        **u,
        fields=fields,
        organizations=rows(c, s.select(orgs).join(members).where(members.c.uid == u.uid)),
        catalog={
            k: rows(c, s.select(t).where(t.c.org == u.org).order_by(t.c.name))
            for k, t in catalog.items()
        },
        maximum=c.scalar(s.select(rules.c.limit_value).where(rules.c.org == u.org)),
    )


@api.post("/switch")
def switch(org: int, request: Request, u=U, c=DB):
    check(c.scalar(s.select(members.c.id).where(members.c.org == org, members.c.uid == u.uid)))
    c.execute(
        sessions.update().where(sessions.c.token == digest(request.cookies["dp"])).values(org=org)
    )
    return True


@api.get("/team")
def team(u=U, c=DB):
    check(u.role == "admin")
    return dict(
        members=rows(
            c,
            s.select(users.c.email, members.c.role).join(members).where(members.c.org == u.org),
        ),
        audit=rows(
            c,
            s.select(audit).where(audit.c.org == u.org).order_by(audit.c.id.desc()).limit(60),
        ),
    )


@api.post("/team")
def invite(email: EmailStr, role: Literal["admin", "editor", "lector"], u=U, c=DB):
    from sqlalchemy.dialects.postgresql import insert

    check(u.role == "admin")
    uid = c.scalar(s.select(users.c.id).where(users.c.email == email.lower()))
    check(uid and uid != u.uid, "Indica otra cuenta registrada", 400)
    c.execute(
        insert(members)
        .values(org=u.org, uid=uid, role=role)
        .on_conflict_do_update(index_elements=["org", "uid"], set_={"role": role})
    )
    return True


@api.post("/settings")
def settings(maximum: int, u=U, c=DB):
    check(u.role == "admin" and 0 < maximum < 1000000000)
    c.execute(rules.update().where(rules.c.org == u.org).values(limit_value=maximum))
    return True


class Entry(BaseModel):
    name: str = Field(min_length=1, max_length=150)
    category: int | None = None


@api.post("/catalog/{key}")
def save(key: str, x: Entry, id: int = 0, u=U, c=DB):
    check(key in catalog)
    t = catalog[key]
    values = {"name": x.name.strip()}
    check(values["name"], "Nombre vacío", 400)
    if key == "products":
        cat = catalog["categories"]
        check(c.scalar(s.select(cat.c.id).where(cat.c.id == x.category, cat.c.org == u.org)))
        values["category"] = x.category
    c.execute(
        t.update().where(t.c.org == u.org, t.c.id == id).values(**values)
        if id
        else t.insert().values(org=u.org, **values)
    )
    return True


@api.delete("/catalog/{key}/{id}")
def remove(key: str, id: int, u=U, c=DB):
    check(key in catalog and u.role == "admin")
    t = catalog[key]
    c.execute(t.delete().where(t.c.org == u.org, t.c.id == id))
    return True


maxsize = int(os.getenv("MAX_BYTES", "10485760"))


@api.post("/upload")
def upload(file: UploadFile, u=U, c=DB):
    raw = file.file.read(maxsize + 1)
    check(0 < len(raw) <= maxsize and len(file.filename) <= 150, "Tamaño inválido", 413)
    try:
        frame = next(frames(raw, file.filename, True)).fillna("").astype(str)
        assert 1 < len(frame.columns) <= 80 and len(frame)
    except Exception:
        raise HTTPException(400, "CSV UTF-8 o XLSX inválido o vacío")
    j = c.scalar(
        jobs.insert()
        .values(org=u.org, name=file.filename, status="DRAFT", data={})
        .returning(jobs.c.id)
    )
    c.execute(files.insert().values(org=u.org, job=j, content=raw))
    return dict(id=j, columns=list(frame.columns), preview=frame.values.tolist())


@api.get("/jobs")
def history(u=U, c=DB):
    return rows(
        c,
        s.select(jobs).where(jobs.c.org == u.org).order_by(jobs.c.id.desc()).limit(100),
    )


@api.post("/jobs/{j}/{action}")
def change(
    j: int,
    action: Literal["validate", "confirm", "cancel", "resume"],
    mapping: dict[str, str],
    u=U,
    c=DB,
):
    cond = s.and_(jobs.c.org == u.org, jobs.c.id == j)
    r = c.execute(s.select(jobs).where(cond).with_for_update()).first()
    check(r)
    if action == "cancel":
        check(r.status not in ["COMPLETED", "CANCELLED"])
        c.execute(jobs.update().where(cond).values(status="CANCELLED"))
        return True
    if action == "validate":
        check(
            r.status in ["FAILED", "DRAFT"]
            and set(mapping) == set(fields)
            and len(set(mapping.values())) == len(fields)
            and all(mapping.values()),
            "Asigna todas las columnas sin repetir",
            400,
        )
        c.execute(jobs.update().where(cond).values(status="PENDING", data=mapping, message=""))
    elif action == "confirm":
        check(r.status == "READY" and r.valid)
        c.execute(jobs.update().where(cond).values(status="PROCESSING", progress=0))
    else:
        check(r.status in ["PENDING", "PROCESSING", "VALIDATING"])
    c.execute(jobs.update().where(cond).values(dispatch_after=None))
    return True


@api.get("/errors/{j}")
def issues(j: int, download: bool = False, u=U, c=DB):
    q = (
        s.select(errors.c.line, errors.c.reason)
        .where(errors.c.org == u.org, errors.c.job == j)
        .order_by(errors.c.line)
    )
    if download:
        return Response(
            render([["Fila", "Motivo"], *c.execute(q)], "csv"),
            media_type="text/csv",
            headers={"Content-Disposition": "attachment; filename=errores.csv"},
        )
    return rows(c, q.limit(100))


class Filters(BaseModel):
    start: date | None = None
    end: date | None = None
    products: int | None = None
    categories: int | None = None
    branches: int | None = None
    salespersons: int | None = None
    customers: int | None = None


@api.get("/metrics")
def metrics(f: Filters = Depends(), u=U, c=DB):
    return summary(c, u.org, f.model_dump(mode="json"))


@api.get("/sales")
def transactions(f: Filters = Depends(), page: int = 0, u=U, c=DB):
    return rows(
        c,
        query(
            u.org,
            f.model_dump(mode="json"),
            sales.c.ref,
            sales.c.day,
            catalog["products"].c.name,
            items.c.units,
            items.c.price,
        )
        .order_by(sales.c.day.desc(), sales.c.id.desc())
        .offset(max(page, 0) * 50)
        .limit(50),
    )


@api.post("/forecast")
def predict(f: Filters, u=U, c=DB):
    result = forecast(c, u.org, f.model_dump(mode="json"))
    check(result, "Se requieren al menos siete meses consecutivos con ventas.", 400)
    c.execute(forecasts.insert().values(org=u.org, data=result))
    return result


@api.post("/report")
def report(
    f: Filters,
    by: Literal["month", "year", "products", "categories", "branches", "salespersons"],
    format: Literal["csv", "xlsx", "pdf"],
    u=U,
    c=DB,
):
    rid = c.scalar(
        reports.insert()
        .values(
            org=u.org,
            name=by,
            data=dict(**f.model_dump(mode="json"), by=by, format=format),
        )
        .returning(reports.c.id)
    )
    i = c.scalar(runs.insert().values(org=u.org, report=rid, status="PENDING").returning(runs.c.id))
    return i


@api.get("/reports")
def listing(u=U, c=DB):
    return rows(
        c,
        s.select(runs.c.id, runs.c.status, runs.c.created, reports.c.data)
        .join(reports, s.and_(runs.c.report == reports.c.id, runs.c.org == reports.c.org))
        .where(runs.c.org == u.org)
        .order_by(runs.c.id.desc())
        .limit(50),
    )


@api.get("/reports/{i}")
def download(i: int, u=U, c=DB):
    r = c.execute(
        s.select(runs.c.content, runs.c.status, reports.c.data)
        .join(reports, s.and_(runs.c.report == reports.c.id, runs.c.org == reports.c.org))
        .where(runs.c.org == u.org, runs.c.id == i)
    ).first()
    check(r)
    check(r.status == "COMPLETED" and r.content is not None, "Reporte aún no disponible", 409)
    return Response(
        bytes(r.content),
        media_type="application/octet-stream",
        headers={"Content-Disposition": "attachment; filename=datapulse." + r.data["format"]},
    )


app.include_router(api)
