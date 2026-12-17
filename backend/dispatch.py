"""Republish unfinished database jobs, including work lost with the broker."""

import logging
import time

import sqlalchemy as sa

from analytics_service import export_task
from db import engine
from schema_v1 import jobs, runs
from worker import ingest

logger = logging.getLogger(__name__)

WORK = (
    (jobs, ("PENDING", "VALIDATING", "PROCESSING"), ingest, 1),
    (runs, ("PENDING",), export_task, -1),
)


def dispatch():
    for table, statuses, task, lock_sign in WORK:
        with engine.begin() as connection:
            now = sa.func.now()
            active = table.c.status.in_(statuses)
            due = sa.or_(table.c.dispatch_after.is_(None), table.c.dispatch_after <= now)
            candidates = connection.scalars(
                sa.select(table.c.id)
                .where(active, due)
                .order_by(table.c.dispatch_after.asc().nulls_first(), table.c.id)
                .limit(25)
                .with_for_update(skip_locked=True)
            ).all()
            ready = []
            for job_id in candidates:
                idle = connection.scalar(
                    sa.select(
                        sa.func.pg_try_advisory_xact_lock(
                            sa.cast(lock_sign * job_id, sa.BigInteger)
                        )
                    )
                )
                connection.execute(
                    table.update()
                    .where(table.c.id == job_id)
                    .values(dispatch_after=now + sa.text("interval '15 seconds'"))
                )
                if idle:
                    ready.append(job_id)

        for job_id in ready:
            try:
                task.apply_async(args=[job_id], retry=False)
            except Exception:
                # The persisted lease expires even if the publisher dies at this point.
                logger.warning("Publicación pendiente para %s %d", table.name, job_id)
                break


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    while True:
        try:
            dispatch()
        except Exception:
            logger.warning("No se pudo leer la cola persistente. Reintentando.")
        time.sleep(1)
