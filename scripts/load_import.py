import argparse
import re
import secrets
import time

import httpx

parser = argparse.ArgumentParser(
    description="Carga sintética para una instancia aislada."
)
parser.add_argument(
    "--api", required=True, help="API en loopback con un puerto de pruebas"
)
base = parser.parse_args().api.rstrip("/") + "/"
if (
    not re.fullmatch(r"http://(?:127[.]0[.]0[.]1|localhost):[0-9]+/api/", base)
    or ":8066/" in base
):
    parser.error("Usa un puerto de pruebas en loopback distinto de 8066")

with httpx.Client(base_url=base, timeout=35, trust_env=False) as client:
    tag = secrets.token_hex(5)
    client.post(
        "register",
        json={
            "email": f"carga-{tag}@datapulse.pe",
            "password": secrets.token_hex(18),
            "name": "Carga ficticia",
        },
    ).raise_for_status()
    columns = [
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
    csv = (
        ",".join(columns)
        + "\n"
        + "".join(
            f"{tag}-{i},2026-01-{i % 28 + 1:02},Lima,Categoría,Producto,Vendedor,Cliente,1,1.00\n"
            for i in range(100000)
        )
    ).encode()
    assert len(csv) < 10 * 1024 * 1024
    print("rows=100000 bytes=", len(csv), flush=True)
    start = time.monotonic()
    response = client.post(
        "upload", files={"file": ("carga-100k.csv", csv, "text/csv")}
    )
    response.raise_for_status()
    job = response.json()["id"]

    def wait(status):
        until = time.monotonic() + 900
        last = None
        while time.monotonic() < until:
            items = client.get("jobs").raise_for_status().json()
            row = next(r for r in items if r["id"] == job)
            if row["status"] == "FAILED":
                raise AssertionError(row.get("message"))
            if row["status"] == status:
                return row
            progress = row["progress"] // 10000
            if progress != last:
                print(row["status"], row["progress"], flush=True)
                last = progress
            time.sleep(2)
        raise TimeoutError(status)

    client.post(
        f"jobs/{job}/validate", json=dict(zip(columns, columns))
    ).raise_for_status()
    ready = wait("READY")
    assert (ready["progress"], ready["valid"]) == (100000, 100000), ready
    print("validated_seconds", round(time.monotonic() - start, 2), flush=True)
    start = time.monotonic()
    client.post(f"jobs/{job}/confirm", json={}).raise_for_status()
    result = wait("COMPLETED")
    assert (result["progress"], result["valid"]) == (100000, 100000), result
    print("confirmed_seconds", round(time.monotonic() - start, 2), flush=True)
    metrics = client.get("metrics", timeout=75).raise_for_status().json()
    assert metrics["tickets"] == 100000 and metrics["total"] == "100000.00", metrics
    assert client.get(f"errors/{job}").raise_for_status().json() == []
    print(
        "verified",
        {"tickets": metrics["tickets"], "total": metrics["total"], "errors": 0},
        flush=True,
    )
