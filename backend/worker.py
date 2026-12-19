import os
import re
from datetime import date
from decimal import Decimal
from io import BytesIO
from itertools import islice
from zipfile import ZipFile

import sqlalchemy as s
from sqlalchemy.dialects.postgresql import insert

from db import engine, queue
from schema_v1 import catalog, errors, files, items, jobs, rules, sales, stage

fields = [
    "referencia",
    "fecha",
    "sucursal",
    "categoria",
    "producto",
    "vendedor",
    "cliente",
    "cantidad",
    "precio",
]
batch = int(os.getenv("BATCH_SIZE", "500"))
limit = int(os.getenv("MAX_ROWS", "100000"))


def frames(raw, name, preview=False):
    import pandas as pd

    buf = BytesIO(raw)
    if name.lower().endswith(".csv"):
        if b"\0" in raw or raw.startswith(b"PK"):
            raise ValueError()
        with pd.read_csv(
            buf,
            dtype=str,
            keep_default_na=False,
            chunksize=6 if preview else batch,
            encoding="utf-8-sig",
            index_col=False,
        ) as reader:
            yield from reader
    elif name.lower().endswith(".xlsx"):
        with ZipFile(buf) as z:
            if (
                len(z.filelist) > 2000
                or sum(f.file_size for f in z.filelist) > 80000000
                or any(
                    re.search("vba|externalLinks|embeddings|activex", n, re.IGNORECASE)
                    for n in z.namelist()
                )
                or b"macroEnabled" in z.read("[Content_Types].xml")
            ):
                raise ValueError()
        if preview:
            yield pd.read_excel(buf, engine="openpyxl", dtype=str, nrows=6, keep_default_na=False)
            return
        from openpyxl import load_workbook

        wb = load_workbook(buf, read_only=True, keep_links=False)
        try:
            rows = wb.worksheets[0].iter_rows()
            head = [str(c.value or "") for c in next(rows)]
            while chunk := list(islice(rows, 6 if preview else batch)):
                yield pd.DataFrame(
                    [
                        [
                            "=FORMULA"
                            if c.data_type == "f"
                            else c.value
                            if c.value is not None
                            else ""
                            for c in row
                        ]
                        for row in chunk
                    ],
                    columns=head,
                )
        finally:
            wb.close()
    else:
        raise ValueError()


def clean(d, max_units):
    if any(not v or len(v) > 150 or v[0] in "=+-@" or "\0" in v for v in d.values()):
        return "Valor vacío, negativo, demasiado largo o fórmula"
    try:
        date.fromisoformat(d["fecha"].removesuffix(" 00:00:00"))
    except ValueError:
        return "Fecha inválida"
    if not re.fullmatch(r"[1-9][0-9]{0,8}", d["cantidad"]) or int(d["cantidad"]) > max_units:
        return "Cantidad inválida"
    if not re.fullmatch(r"[0-9]{1,12}(\.\d{1,2})?", d["precio"]) or Decimal(d["precio"]) <= 0:
        return "Precio inválido"
    return ""


def persist(c, o, rows):
    ids = {}
    for k, label in zip(catalog, ["sucursal", "categoria", "cliente", "vendedor", "producto"]):
        t = catalog[k]
        names = {d[label]: d for d in rows}
        values = [
            dict(
                org=o,
                name=n,
                **({"category": ids["categories"][d["categoria"]]} if k == "products" else {}),
            )
            for n, d in sorted(names.items())
        ]
        c.execute(insert(t).on_conflict_do_nothing(), values)
        ids[k] = dict(
            c.execute(s.select(t.c.name, t.c.id).where(t.c.org == o, t.c.name.in_(names))).all()
        )
    new = dict(
        c.execute(
            insert(sales)
            .values(
                [
                    dict(
                        org=o,
                        ref=d["referencia"],
                        day=date.fromisoformat(d["fecha"].split(" ")[0]),
                        branch=ids["branches"][d["sucursal"]],
                        seller=ids["salespersons"][d["vendedor"]],
                        customer=ids["customers"][d["cliente"]],
                    )
                    for d in rows
                ]
            )
            .on_conflict_do_nothing()
            .returning(sales.c.ref, sales.c.id)
        ).all()
    )
    if new:
        c.execute(
            items.insert(),
            [
                dict(
                    org=o,
                    sale=new[d["referencia"]],
                    product=ids["products"][d["producto"]],
                    units=int(d["cantidad"]),
                    price=Decimal(d["precio"]),
                )
                for d in rows
                if d["referencia"] in new
            ],
        )
    return new


def process(j):
    where = jobs.c.id == j
    with engine.begin() as c:
        job = c.execute(s.select(jobs).where(where).with_for_update()).one()
        o = job.org
        if job.status in ("PENDING", "VALIDATING"):
            c.execute(jobs.update().where(where).values(status="VALIDATING", progress=0, valid=0))
            for t in [stage, errors]:
                c.execute(t.delete().where(t.c.job == j))
            raw = c.scalar(s.select(files.c.content).where(files.c.job == j))
            maximum = (
                c.scalar(
                    s.select(rules.c.limit_value).where(
                        rules.c.org == o, rules.c.name == "max_units"
                    )
                )
                or 1000000
            )
        elif job.status != "PROCESSING":
            return
    if job.status != "PROCESSING":
        assigned = {}
        count = 0
        for frame in frames(raw, job.name):
            if count + len(frame) > limit:
                raise ValueError()
            df = (
                frame[[job.data[k] for k in fields]]
                .fillna("")
                .astype(str)
                .apply(lambda x: x.str.strip())
            )
            df.columns = fields
            with engine.begin() as c:
                if c.scalar(s.select(jobs.c.status).where(where).with_for_update()) != "VALIDATING":
                    return
                seen = set()
                for t in [sales, stage]:
                    seen.update(
                        c.scalars(
                            s.select(t.c.ref).where(
                                t.c.org == o,
                                t.c.ref.in_(df.referencia.tolist()),
                                t.c.job == j if t is stage else s.true(),
                            )
                        )
                    )
                product, category = catalog["products"], catalog["categories"]
                assigned.update(
                    c.execute(
                        s.select(product.c.name, category.c.name)
                        .join(category)
                        .where(
                            product.c.org == o,
                            category.c.org == o,
                            product.c.name.in_(df.producto.tolist()),
                        )
                    ).all()
                )
                good, bad = [], []
                for d, duplicate in zip(df.to_dict("records"), df.referencia.duplicated()):
                    count += 1
                    base = dict(org=o, job=j, line=count + 1)
                    reason = (
                        "Referencia duplicada"
                        if duplicate or d["referencia"] in seen
                        else clean(d, maximum)
                    )
                    if (
                        not reason
                        and assigned.setdefault(d["producto"], d["categoria"]) != d["categoria"]
                    ):
                        reason = "La categoría no coincide con el producto"
                    if reason:
                        bad.append(dict(**base, reason=reason))
                    else:
                        good.append(dict(**base, ref=d["referencia"], data=d))
                if good:
                    c.execute(stage.insert(), good)
                if bad:
                    c.execute(errors.insert(), bad)
                c.execute(
                    jobs.update()
                    .where(where)
                    .values(progress=count, valid=jobs.c.valid + len(good))
                )
        with engine.begin() as c:
            c.execute(
                jobs.update().where(where, jobs.c.status == "VALIDATING").values(status="READY")
            )
    else:
        while True:
            with engine.begin() as c:
                state = c.execute(s.select(jobs).where(where).with_for_update()).one()
                if state.status != "PROCESSING":
                    return
                chunk = c.execute(
                    s.select(stage).where(stage.c.job == j).order_by(stage.c.id).limit(batch)
                ).all()
                if not chunk:
                    c.execute(jobs.update().where(where).values(status="COMPLETED"))
                    return
                new = persist(c, o, [r.data for r in chunk])
                for r in chunk:
                    if r.ref not in new:
                        c.execute(
                            errors.insert().values(
                                org=o,
                                job=j,
                                line=r.line,
                                reason="Duplicado concurrente",
                            )
                        )
                c.execute(stage.delete().where(stage.c.job == j, stage.c.id <= chunk[-1].id))
                c.execute(
                    jobs.update()
                    .where(where)
                    .values(
                        progress=state.progress + len(chunk),
                        valid=state.valid - len(chunk) + len(new),
                    )
                )


@queue.task(bind=True, max_retries=3)
def ingest(self, j):
    try:
        with engine.connect() as lock:
            if not lock.scalar(s.text("select pg_try_advisory_lock(:j)"), {"j": j}):
                return
            try:
                process(j)
            finally:
                lock.execute(s.text("select pg_advisory_unlock(:j)"), {"j": j})
    except Exception as e:
        if isinstance(e, s.exc.OperationalError):
            if self.request.retries < 3:
                raise self.retry(countdown=5)
            return  # The dispatcher will republish the unfinished job.
        with engine.begin() as c:
            c.execute(
                jobs.update()
                .where(jobs.c.id == j, jobs.c.status.in_(("PENDING", "VALIDATING", "PROCESSING")))
                .values(
                    status="FAILED",
                    message="Revise formato, límites y columnas. " + type(e).__name__,
                )
            )


from analytics_service import export_task as export_task
