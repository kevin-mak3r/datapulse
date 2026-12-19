from datetime import date
from decimal import Decimal
from io import BytesIO

import sqlalchemy as s

from db import engine, queue
from schema_v1 import catalog, errors, jobs, reports, runs
from schema_v1 import items as b
from schema_v1 import sales as a

p = catalog["products"]
dims = {
    "branches": a.c.branch,
    "products": b.c.product,
    "categories": p.c.category,
    "salespersons": a.c.seller,
    "customers": a.c.customer,
}
source = a.join(b).join(p)
money = s.func.sum(b.c.price * b.c.units).label("income")


def query(o, f, *cols, dimension=None):
    tables = [a, b, p]
    selected = source
    if dimension in dims and dimension != "products":
        tables.append(catalog[dimension])
        selected = source.join(catalog[dimension])

    q = s.select(*cols).select_from(selected).where(*[t.c.org == o for t in tables])
    for key, col in dims.items():
        if f.get(key):
            q = q.where(col == int(f[key]))
    if f.get("start"):
        q = q.where(a.c.day >= date.fromisoformat(f["start"]))
    if f.get("end"):
        q = q.where(a.c.day <= date.fromisoformat(f["end"]))
    return q


def group(c, o, f, key):
    x = (
        s.func.to_char(a.c.day, {"month": "YYYY-MM", "year": "YYYY", "day": "YYYY-MM-DD"}[key])
        if key not in dims
        else catalog[key].c.name
    )
    q = query(
        o,
        f,
        x.label("name"),
        money,
        s.func.sum(b.c.units).label("units"),
        s.func.count(s.distinct(a.c.id)).label("tickets"),
        dimension=key,
    ).group_by(x)
    if key == "products":
        return q.order_by(s.func.sum(b.c.units).desc(), x)
    return q.order_by(money.desc() if key in dims else x, x)


def summary(c, o, f):
    import pandas as pd

    # Tras una carga, las estadísticas de filas por organización pueden estar desactualizadas.
    c.execute(s.text("SET LOCAL enable_nestloop = off"))
    total, n = c.execute(query(o, f, money, s.func.count(s.distinct(a.c.id)))).one()
    total = total or Decimal(0)
    result = {
        k: [
            dict(r)
            for r in c.execute(
                group(c, o, f, k).limit(None if k == "branches" else 10)
                if k in dims
                else group(c, o, f, k)
            ).mappings()
        ]
        for k in [*dims, "month", "year"]
    }
    for key in ["month", "year"]:
        series = result[key]
        if series:
            frame = pd.DataFrame(series).groupby("name").income.sum()
            for row in series:
                prev = str(pd.Period(row["name"], freq="M" if key == "month" else "Y") - 1)
                base = frame.get(prev)
                row["growth"] = round((row["income"] / base - 1) * 100, 2) if base else None
    return dict(
        **result,
        total=str(total),
        tickets=n,
        average=str(round(total / n, 2) if n else 0),
        issues=c.scalar(s.select(s.func.count()).select_from(errors).where(errors.c.org == o)),
        imports=c.scalar(s.select(s.func.count()).select_from(jobs).where(jobs.c.org == o)),
    )


def forecast(c, o, f):
    import pandas as pd

    rows = c.execute(group(c, o, f, "month")).all()
    if len(rows) < 7 or len(pd.period_range(rows[0].name, rows[-1].name, freq="M")) != len(rows):
        return None
    y = [r.income for r in rows]
    mae = sum(abs(sum(y[i - 3 : i]) / 3 - y[i]) for i in range(len(y) - 3, len(y))) / 3
    return dict(
        method="Media móvil de 3 meses",
        horizon=str(pd.Period(rows[-1].name, freq="M") + 1),
        estimate=str(round(sum(y[-3:]) / 3, 2)),
        mae=str(round(mae, 2)),
        months=len(y),
        start=rows[0].name,
        end=rows[-1].name,
        filters=f,
        limitations="Validación temporal en los últimos tres meses. Los meses parciales y la estacionalidad pueden sesgar la estimación.",
    )


def safe(v):
    return "'" + v if isinstance(v, str) and v.lstrip().startswith(("=", "+", "-", "@")) else v


def render(rows, fmt):
    out = BytesIO()
    if fmt == "xlsx":
        from openpyxl import Workbook

        wb = Workbook(write_only=True)
        sheet = wb.create_sheet("Ventas")
    elif fmt == "pdf":
        from fpdf import FPDF

        pdf = FPDF()
        pdf.add_page()
        pdf.set_font("Helvetica", size=10)
    else:
        import csv
        from io import TextIOWrapper

        wrapper = TextIOWrapper(out, encoding="utf-8-sig")
        writer = csv.writer(wrapper)
    for row in rows:
        line = list(map(safe, row))
        if fmt == "xlsx":
            sheet.append(line)
        elif fmt == "pdf":
            pdf.multi_cell(
                0,
                7,
                "  |  ".join(map(str, line)).encode("latin1", "replace").decode("latin1"),
                new_x="LMARGIN",
            )
        else:
            writer.writerow(line)
    if fmt == "xlsx":
        from openpyxl import Workbook

        wb.save(out)
    elif fmt == "pdf":
        return bytes(pdf.output())
    else:
        wrapper.flush()
    return out.getvalue()


@queue.task
def export_task(i):
    with engine.connect() as lock:
        if not lock.scalar(s.text("select pg_try_advisory_lock(:key)"), {"key": -i}):
            return
        try:
            export_pending(i)
        finally:
            lock.execute(s.text("select pg_advisory_unlock(:key)"), {"key": -i})


def export_pending(i):
    from itertools import chain

    try:
        with engine.begin() as c:
            r = c.execute(
                s.select(reports)
                .join(runs)
                .where(runs.c.id == i, runs.c.status == "PENDING", runs.c.org == reports.c.org)
            ).one_or_none()
            if r is None:
                return
            f = r.data
            q = group(c, r.org, f, f["by"])
            content = render(
                chain(
                    [["Grupo", "Ingresos PEN", "Unidades", "Ventas"]],
                    c.execution_options(stream_results=True).execute(q),
                ),
                f["format"],
            )
        with engine.begin() as c:
            c.execute(
                runs.update().where(runs.c.id == i).values(status="COMPLETED", content=content)
            )
    except s.exc.OperationalError:
        return  # The dispatcher will retry when PostgreSQL is available.
    except Exception:
        with engine.begin() as c:
            c.execute(runs.update().where(runs.c.id == i).values(status="FAILED"))
        raise
