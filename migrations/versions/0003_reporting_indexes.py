"""Add indexes for dispatch queues and selective report periods."""

from alembic import op

from migrations.sql_files import run_sql

revision = "0003_reporting_indexes"
down_revision = "0002_address_archiving"


def upgrade() -> None:
    """Index the three representative query access patterns."""
    run_sql("indexes/performance_candidates.sql")


def downgrade() -> None:
    """Drop optional report indexes while preserving invariant indexes."""
    for name in ("ix_orders_pending_due", "ix_assignments_active_time", "ix_attempts_finished_at"):
        op.execute(f"DROP INDEX courier.{name}")
