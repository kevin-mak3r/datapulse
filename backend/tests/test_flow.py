import os
import secrets
import subprocess
import time
from io import BytesIO
from pathlib import Path

import httpx
import pytest
from openpyxl import load_workbook

from analytics_service import safe
from worker import clean, fields

base = os.getenv("TEST_API_URL", "http://127.0.0.1:8066/api/")
samples = Path(__file__).resolve().parents[2] / "database" / "samples"


def account():
    c = httpx.Client(base_url=base, timeout=20, trust_env=False)
    body = dict(
        email=secrets.token_hex(9) + "@datapulse.pe",
        password=secrets.token_hex(14),
        name="Pruebas locales",
    )
    assert c.post("register", json=body).status_code == 200
    return c, body


def wait(c, j, status):
    for _ in range(150):
        r = next(x for x in c.get("jobs").json() if x["id"] == j)
        assert r["status"] != "FAILED", r
        if r["status"] == status:
            return r
        time.sleep(0.3)
    pytest.fail(str(r))


def upload(c, name, raw=None):
    r = c.post("upload", files={"file": (name, raw or (samples / name).read_bytes())})
    assert r.status_code == 200, r.text
    return r.json()["id"]


def validate(c, j, mapping=None):
    r = c.post(f"jobs/{j}/validate", json=mapping or dict(zip(fields, fields)))
    assert r.status_code == 200, r.text
    return wait(c, j, "READY")


def confirm(c, j):
    assert c.post(f"jobs/{j}/confirm", json={}).status_code == 200
    return wait(c, j, "COMPLETED")


def test_clean():
    row = dict(
        zip(fields, ["1", "2026-01-01", "Lima", "Uno", "Dos", "Tres", "Cuatro", "1", "10.01"])
    )
    assert not clean(row, 10)
    for key, v in [
        ("fecha", "2025-02-29"),
        ("cantidad", "11"),
        ("precio", "-5"),
        ("precio", "1.005"),
        ("cliente", ""),
    ]:
        assert clean(dict(row, **{key: v}), 10)
    assert safe(" =cmd").startswith("'")


def test_access():
    c, x = account()
    assert c.get("metrics").json()["tickets"] == 0
    assert c.post("forecast", json={}).status_code == 400
    assert c.post("logout", json={}).is_success
    anonymous = c.get("metrics")
    assert anonymous.status_code == 401
    assert anonymous.json()["detail"] == "Inicia sesión"
    assert c.post("login", json=x).is_success
    other, y = account()
    assert c.post("team", params=dict(email=y["email"], role="lector")).is_success
    assert other.post("switch", params=dict(org=c.get("me").json()["org"])).is_success
    assert other.post("catalog/branches", json={"name": "Otra"}).status_code == 403


def test_bad_files():
    c, _ = account()
    for name in ["bad.xlsx", "bad.csv", "a.exe"]:
        assert c.post("upload", files={"file": (name, b"bad")}).status_code == 400
    j = upload(c, "missing.csv", b"x,y\n1,2")
    assert c.post(f"jobs/{j}/validate", json={"x": "y"}).status_code == 400


@pytest.mark.parametrize("ext", ["csv", "xlsx"])
def test_import(ext):
    c, _ = account()
    other, _ = account()
    j = upload(c, "errores." + ext)
    assert other.post(f"jobs/{j}/cancel", json={}).status_code == 403
    assert validate(c, j)["valid"] == 2
    assert len(c.get(f"errors/{j}").json()) == 4
    assert len(c.get(f"errors/{j}?download=true").content) > 40
    assert confirm(c, j)["valid"] == 2
    assert c.get("metrics").json()["total"] == "350.90"
    assert c.get("metrics?end=2026-12-01").json()["total"] == "251.00"
    assert other.get("metrics").json()["tickets"] == 0
    assert validate(c, upload(c, "ventas." + ext))["valid"] == 0
    for fmt in ["csv", "xlsx", "pdf"]:
        i = c.post("report?by=branches&format=" + fmt, json={"end": "2026-12-01"}).json()
        for _ in range(60):
            r = c.get(f"reports/{i}")
            if r.is_success:
                break
            time.sleep(0.3)
        assert r.is_success
        assert other.get(f"reports/{i}").status_code == 403
        if fmt == "csv":
            assert "251.00" in r.text and "Cusco" not in r.text
        if fmt == "xlsx":
            assert load_workbook(BytesIO(r.content)).active["A2"].value == "Lima"
        if fmt == "pdf":
            assert r.content.startswith(b"%PDF")


def test_mapping_batches():
    c, _ = account()
    header = ",".join(fields).replace("fecha", "Date")
    raw = (
        header
        + "\n"
        + "".join(f"R{i},2026-{i % 9 + 1:02}-01,Lima,A,B,C,D,1,10.01\n" for i in range(1100))
    )
    j = upload(c, "mapped.csv", raw.encode())
    assert validate(c, j, dict(zip(fields, fields), fecha="Date"))["valid"] == 1100
    confirm(c, j)
    assert c.get("metrics").json()["total"] == "11011.00"
    assert c.post("forecast", json={}).json()["months"] == 9


@pytest.mark.skipif(
    os.getenv("RESTART_TEST") != "1",
    reason="Reinicio explícito solo en Compose de pruebas",
)
def test_restart():
    c, _ = account()
    raw = (
        ",".join(fields)
        + "\n"
        + "".join(f"R{i},2026-01-01,Lima,A,B,C,D,1,1.00\n" for i in range(12000))
    )
    j = upload(c, "restart.csv", raw.encode())
    validate(c, j)
    c.post(f"jobs/{j}/confirm", json={})
    for _ in range(200):
        r = c.get("jobs").json()[0]
        if 0 < r["progress"] < 12000:
            break
        time.sleep(0.03)
    assert 0 < r["progress"] < 12000
    subprocess.run(["docker", "compose", "restart", "-t", "0", "worker"], check=True)
    wait(c, j, "COMPLETED")
    assert c.get("metrics").json()["tickets"] == 12000


def test_organization_boundaries():
    owner, _ = account()
    outsider, identity = account()
    org = owner.get("me").json()["org"]
    job = upload(owner, "errores.csv")
    validate(owner, job)
    report = owner.post("report?by=branches&format=csv", json={}).json()
    assert outsider.post("switch", params={"org": org}).status_code == 403
    assert all(row["id"] != job for row in outsider.get("jobs").json())
    assert outsider.get(f"errors/{job}").json() == []
    for action in ("validate", "confirm", "resume", "cancel"):
        assert outsider.post(f"jobs/{job}/{action}", json={}).status_code == 403
    assert outsider.get(f"reports/{report}").status_code == 403
    assert owner.post("team", params={"email": identity["email"], "role": "lector"}).is_success
    assert outsider.post("switch", params={"org": org}).is_success
    assert outsider.get(f"errors/{job}").json()
    assert outsider.post(f"jobs/{job}/confirm", json={}).status_code == 403
    assert outsider.post("upload", files={"file": ("ventas.csv", b"x,y\n1,2")}).status_code == 403


@pytest.mark.skipif(os.getenv("BROKER_TEST") != "1", reason="Solo en Compose aislado")
def test_recovers_import_and_report_after_broker_outage():
    owner, _ = account()
    job = upload(owner, "ventas.csv")
    subprocess.run(["docker", "compose", "stop", "redis"], check=True)
    try:
        assert owner.post(f"jobs/{job}/validate", json=dict(zip(fields, fields))).is_success
        response = owner.post("report?by=branches&format=csv", json={})
        assert response.is_success
        report = response.json()
        assert owner.get(f"reports/{report}").status_code == 409
    finally:
        subprocess.run(["docker", "compose", "start", "redis"], check=True)

    wait(owner, job, "READY")
    for _ in range(150):
        result = owner.get(f"reports/{report}")
        if result.is_success:
            break
        time.sleep(0.3)
    assert result.is_success
    assert "Ingresos PEN" in result.content.decode("utf-8-sig")
    assert confirm(owner, job)["valid"] == 2


def test_cancelled_import_cannot_be_confirmed_or_resumed():
    owner, _ = account()
    job = upload(owner, "ventas.csv")
    validate(owner, job)
    assert owner.post(f"jobs/{job}/cancel", json={}).is_success
    assert wait(owner, job, "CANCELLED")["valid"] == 2
    for action in ("confirm", "resume", "cancel"):
        assert owner.post(f"jobs/{job}/{action}", json={}).status_code == 403
    assert owner.get("metrics").json()["tickets"] == 0


def test_reports_support_each_group_and_reject_invalid_options():
    owner, _ = account()
    job = upload(owner, "ventas.xlsx")
    validate(owner, job)
    confirm(owner, job)
    for invalid in ("by=unknown&format=csv", "by=month&format=exe"):
        assert owner.post(f"report?{invalid}", json={}).status_code == 422
    groups = ("month", "year", "products", "categories", "branches", "salespersons")
    ids = [owner.post(f"report?by={key}&format=csv", json={}).json() for key in groups]
    for report_id in ids:
        for _ in range(100):
            response = owner.get(f"reports/{report_id}")
            if response.is_success:
                break
            time.sleep(0.3)
        assert response.is_success
        assert response.headers["Content-Disposition"].endswith("datapulse.csv")
        assert "Ingresos PEN" in response.content.decode("utf-8-sig")
