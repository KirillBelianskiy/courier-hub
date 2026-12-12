"""Protect accounts, validate delivery deadlines and record cancellation time."""

from alembic import op

from app.core.config import get_settings
from migrations.sql_files import run_sql

revision = "0004_runtime_guards"
down_revision = "0003_reporting_indexes"


def app_role() -> str:
    """Quote the database identifier for GRANT and REVOKE."""
    return '"' + get_settings().db_app_user.replace('"', '""') + '"'


def upgrade() -> None:
    """Replace the history function in place and restrict runtime writes."""
    run_sql("0004/record_status_change.sql")
    run_sql("0004/guards.sql", APP_ROLE=app_role())


def downgrade() -> None:
    """Restore the previous trigger and application privileges without changing rows."""
    run_sql("0004/remove_guards.sql", APP_ROLE=app_role())
    op.execute("DROP TRIGGER record_status_change ON courier.delivery_orders")
    op.execute("DROP FUNCTION courier.record_status_change()")
    run_sql("0001/triggers/record_status_change.sql")
    run_sql("0001/roles/application_grants.sql", APP_ROLE=app_role())
