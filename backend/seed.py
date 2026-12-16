import os
import random
from pathlib import Path

import pandas as pd
import sqlalchemy as s

from db import engine
from main import Login, create
from schema_v1 import members, users
from worker import fields, persist

email = "demo@datapulse.pe"


def seed():
    rng = random.Random(61)
    with engine.begin() as c:
        o = c.scalar(
            s.select(members.c.org).join(users).where(users.c.email == email).order_by(members.c.id)
        )
        if not o:
            o = create(
                c,
                Login(
                    email=email,
                    password=os.environ["DEMO_PASSWORD"],
                    name="Andes Retail · DEMO",
                ),
            )
        rows = []
        for i, dt in enumerate(pd.date_range("2025-01-01", "2026-11-30")):
            for n in range(rng.randint(2, 6) + i // 180):
                product, category, price = rng.choice(
                    [
                        ("Monitor Q27", "Pantallas", 849),
                        ("Teclado Nova", "Accesorios", 159),
                        ("Mouse Air", "Accesorios", 99),
                        ("Audífonos Pro", "Audio", 249),
                        ("Dock USB-C", "Accesorios", 329),
                        ("Altavoz Mini", "Audio", 179),
                        ("Cámara HD", "Video", 299),
                    ]
                )
                rows.append(
                    dict(
                        zip(
                            fields,
                            [
                                f"DP-{i}-{n}",
                                dt.date().isoformat(),
                                rng.choice(
                                    [
                                        "Miraflores",
                                        "Miraflores",
                                        "San Isidro",
                                        "Arequipa",
                                        "Trujillo",
                                    ]
                                ),
                                category,
                                product,
                                rng.choice(
                                    [
                                        "Lucía Díaz",
                                        "Diego León",
                                        "Andrea Ríos",
                                        "Luis Prado",
                                    ]
                                ),
                                f"Cliente {rng.randrange(100):03}",
                                str(rng.randint(1, 4)),
                                str(price),
                            ],
                        )
                    )
                )
        for start in range(0, len(rows), 500):
            persist(c, o, rows[start : start + 500])
        print(len(rows), "ventas demo previstas")


def samples():
    folder = Path("../database/samples")
    folder.mkdir(parents=True, exist_ok=True)
    df = pd.DataFrame(
        [
            [
                "EX-1",
                "2026-12-01",
                "Lima",
                "Audio",
                "Micrófono",
                "Sofía",
                "Cliente A",
                "2",
                "125.50",
            ],
            [
                "EX-2",
                "2026-12-02",
                "Cusco",
                "Video",
                "Trípode",
                "Martín",
                "Cliente B",
                "1",
                "99.90",
            ],
        ],
        columns=fields,
    )
    for name in ["ventas", "errores"]:
        if name == "errores":
            df = pd.concat([df, df, df], ignore_index=True)
            df.loc[2, "referencia"] = "EX-3"
            df.loc[2, "fecha"] = "2026-02-31"
            df.loc[3, "referencia"] = "EX-4"
            df.loc[3, "precio"] = "-5"
        df.to_csv(folder / (name + ".csv"), index=False)
        df.to_excel(folder / (name + ".xlsx"), index=False)


if __name__ == "__main__":
    seed()
