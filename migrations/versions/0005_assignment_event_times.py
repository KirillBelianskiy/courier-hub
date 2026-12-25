"""Сохраняет порядок событий назначения при переводе системных часов назад."""

from migrations.sql_files import run_sql

revision = "0005_assignment_event_times"
down_revision = "0004_runtime_guards"

MANAGE_DELIVERY = "0001/functions/manage_delivery.sql"
COMPLETE_DELIVERY = "0001/functions/complete_delivery.sql"
REPLACE_FUNCTION = {"CREATE FUNCTION": "CREATE OR REPLACE FUNCTION"}


def upgrade() -> None:
    """Метки забора и закрытия не могут быть раньше предыдущего события."""
    after_assignment = "greatest(clock_timestamp(), target.assigned_at)"
    after_pickup = "greatest(clock_timestamp(), target.picked_up_at)"
    run_sql(
        MANAGE_DELIVERY,
        **REPLACE_FUNCTION,
        **{
            "picked_up_at = clock_timestamp()": f"picked_up_at = {after_assignment}",
            "ended_at = clock_timestamp()": f"ended_at = {after_assignment}",
        },
    )
    run_sql(
        COMPLETE_DELIVERY,
        **REPLACE_FUNCTION,
        **{"finished := clock_timestamp()": f"finished := {after_pickup}"},
    )


def downgrade() -> None:
    """Восстанавливает исходные функции, сохраняя данные и разрешения."""
    run_sql(MANAGE_DELIVERY, **REPLACE_FUNCTION)
    run_sql(COMPLETE_DELIVERY, **REPLACE_FUNCTION)
