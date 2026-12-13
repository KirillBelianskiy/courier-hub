"""Индексы для очередей диспетчера и отчётов за период."""

from alembic import op

from migrations.sql_files import run_sql

revision = "0003_reporting_indexes"
down_revision = "0002_address_archiving"


def upgrade() -> None:
    """Добавляет индексы для трёх типовых запросов."""
    run_sql("0003/performance_candidates.sql")


def downgrade() -> None:
    """Удаляет индексы отчётов, сохраняя индексы целостности."""
    for name in ("ix_orders_pending_due", "ix_assignments_active_time", "ix_attempts_finished_at"):
        op.execute(f"DROP INDEX courier.{name}")
