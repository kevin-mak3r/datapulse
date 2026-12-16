from alembic import context
from db import engine
from schema_v1 import meta

with engine.begin() as conn:
    context.configure(connection=conn, target_metadata=meta)
    context.run_migrations()
