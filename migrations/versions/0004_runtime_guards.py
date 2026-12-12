"""Защита учётных записей, проверка сроков и фиксация времени отмены."""

from alembic import op

from app.core.config import get_settings
from migrations.sql_files import run_sql

revision = "0004_runtime_guards"
down_revision = "0003_reporting_indexes"


def app_role() -> str:
    """Экранирует идентификатор роли для команд GRANT и REVOKE."""
    return '"' + get_settings().db_app_user.replace('"', '""') + '"'


def upgrade() -> None:
    """Заменяет функцию истории и ограничивает права прикладной роли на запись."""
    run_sql("0004/record_status_change.sql")
    run_sql("0004/guards.sql", APP_ROLE=app_role())


def downgrade() -> None:
    """Восстанавливает прежний триггер и права без изменения строк."""
    run_sql("0004/remove_guards.sql", APP_ROLE=app_role())
    op.execute("DROP TRIGGER record_status_change ON courier.delivery_orders")
    op.execute("DROP FUNCTION courier.record_status_change()")
    run_sql("0001/triggers/record_status_change.sql")
    run_sql("0001/roles/application_grants.sql", APP_ROLE=app_role())
