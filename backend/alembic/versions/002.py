from alembic import op

revision = "002"
down_revision = "001"


def upgrade():
    # Revision 001 builds from model metadata, including new columns on a fresh DB.
    op.execute("ALTER TABLE import_jobs ADD COLUMN IF NOT EXISTS dispatch_after timestamptz")
    op.execute("ALTER TABLE report_executions ADD COLUMN IF NOT EXISTS dispatch_after timestamptz")
    op.execute(
        "CREATE INDEX IF NOT EXISTS import_dispatch ON import_jobs (dispatch_after, id) "
        "WHERE status IN ('PENDING', 'VALIDATING', 'PROCESSING')"
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS report_dispatch ON report_executions (dispatch_after, id) "
        "WHERE status = 'PENDING'"
    )


def downgrade():
    op.drop_column("import_jobs", "dispatch_after")
    op.drop_column("report_executions", "dispatch_after")
