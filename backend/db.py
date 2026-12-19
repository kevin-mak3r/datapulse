import os
from pathlib import Path

from celery import Celery
from dotenv import load_dotenv
from sqlalchemy import create_engine

load_dotenv(Path(__file__).resolve().parents[1] / ".env")
portfolio_demo = os.getenv("PORTFOLIO_DEMO") == "1"
if portfolio_demo and not os.getenv("DATABASE_URL"):
    raise RuntimeError("The portfolio requires DATABASE_URL")

engine = create_engine(
    os.getenv("DATABASE_URL")
    or f"postgresql+psycopg://datapulse:{os.environ['DB_PASSWORD']}@localhost:55436/datapulse_db",
    pool_pre_ping=True,
    **({"pool_size": 1, "max_overflow": 0, "pool_timeout": 5} if portfolio_demo else {}),
)
queue = Celery(
    "pulse",
    broker=(
        "memory://" if portfolio_demo else
        os.getenv("BROKER_URL") or f"redis://:{os.environ['REDIS_PASSWORD']}@localhost:6386/0"
    ),
    include=["worker"],
)
queue.conf.update(
    task_acks_late=True,
    task_reject_on_worker_lost=True,
    worker_prefetch_multiplier=1,
    broker_transport_options={"visibility_timeout": 300},
    task_ignore_result=True,
)
