"""Benchmark authenticated reads against the isolated recruiter demo."""

import argparse
import statistics
import time
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import httpx

BASE_URL = "http://127.0.0.1:8069/api/"
PATHS = ("metrics", "metrics?start=2026-01-01", "sales?page=0", "jobs", "reports")


def settings(path):
    return dict(
        line.split("=", 1) for line in path.read_text().splitlines() if "=" in line
    )


def p95(times):
    ordered = sorted(times)
    return ordered[max(0, (95 * len(ordered) + 99) // 100 - 1)]


def run(env_file, seconds, workers):
    password = settings(env_file)["DEMO_PASSWORD"]
    with httpx.Client(base_url=BASE_URL, timeout=10, trust_env=False) as client:
        client.post(
            "login", json={"email": "demo@datapulse.pe", "password": password}
        ).raise_for_status()
        baseline = client.get("metrics").raise_for_status().json()
        if baseline["tickets"] < 3806:
            raise RuntimeError("La demo debe contener las ventas ficticias")
        cookies = dict(client.cookies)
        start = time.monotonic() + 1

        def lane(index):
            with httpx.Client(
                base_url=BASE_URL, cookies=cookies, timeout=5, trust_env=False
            ) as session:
                result = []
                for second in range(seconds):
                    point = start + second + index / workers
                    time.sleep(max(0, point - time.monotonic()))
                    path = PATHS[(index + second) % len(PATHS)]
                    before = time.monotonic()
                    try:
                        response = session.get(path)
                        response.raise_for_status()
                        response.json()
                        status = "ok"
                    except (httpx.HTTPError, ValueError) as error:
                        status = type(error).__name__
                    elapsed = (time.monotonic() - before) * 1000
                    result.append((path, status, elapsed))
                return result

        with ThreadPoolExecutor(max_workers=workers) as pool:
            results = [row for batch in pool.map(lane, range(workers)) for row in batch]

        if baseline != client.get("metrics").raise_for_status().json():
            raise RuntimeError("Las métricas cambiaron durante la prueba de lectura")

    errors = Counter(status for _, status, _ in results if status != "ok")
    success = defaultdict(list)
    for path, status, elapsed in results:
        if status == "ok":
            success[path].append(elapsed)
    times = [elapsed for batch in success.values() for elapsed in batch]
    print(f"requests={len(results)} successes={len(times)} errors={dict(errors)}")
    if times:
        print(f"p50_ms={statistics.median(times):.2f} p95_ms={p95(times):.2f}")
    for path, batch in success.items():
        print(f"{path} count={len(batch)} p95_ms={p95(batch):.2f}")
    print(
        f"demo_sales={baseline['tickets']} total={baseline['total']}; metrics_unchanged=True"
    )
    if errors:
        raise SystemExit(1)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--env-file", type=Path, required=True)
    parser.add_argument("--seconds", type=int, default=180)
    parser.add_argument("--workers", type=int, default=6)
    args = parser.parse_args()
    if args.seconds < 1 or not 1 <= args.workers <= 20:
        parser.error("Usa una duración positiva y entre 1 y 20 clientes")
    run(args.env_file, args.seconds, args.workers)
