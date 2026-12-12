"""Create the courier baseline and server-side operations."""

from alembic import op

from app.core.config import get_settings
from migrations.sql_files import run_sql

revision = "0001_initial_schema"
down_revision = None

SCRIPTS = (
    "schema/0001.sql",
    "functions/validate_order_composition.sql",
    "triggers/validate_order_composition.sql",
    "triggers/protect_parcels.sql",
    "triggers/protect_order_identity.sql",
    "triggers/protect_service_terms.sql",
    "triggers/protect_courier_zones.sql",
    "triggers/validate_order_status.sql",
    "triggers/record_status_change.sql",
    "triggers/audit_delivery_orders.sql",
    "triggers/audit_courier_assignments.sql",
    "functions/assign_courier.sql",
    "functions/complete_delivery.sql",
    "functions/manage_delivery.sql",
    "views/v_active_deliveries.sql",
    "views/v_courier_performance.sql",
    "views/mv_zone_daily_statistics.sql",
    "functions/refresh_zone_daily_statistics.sql",
    "roles/application_grants.sql",
)


def upgrade() -> None:
    """Create the schema objects and grant only runtime capabilities."""
    settings = get_settings()
    app_role = '"' + settings.db_app_user.replace('"', '""') + '"'
    timezone = "'" + settings.city_timezone.replace("'", "''") + "'"
    for script in SCRIPTS:
        run_sql(f"0001/{script}", APP_ROLE=app_role, CITY_TIMEZONE=timezone)


def downgrade() -> None:
    """Remove courier objects while keeping the schema and Alembic version table."""
    for name in ("v_active_deliveries", "v_courier_performance"):
        op.execute(f"DROP VIEW courier.{name}")
    op.execute("DROP MATERIALIZED VIEW courier.mv_zone_daily_statistics")
    op.execute(
        "DROP TABLE courier.audit_log, courier.order_status_history, courier.delivery_attempts, "
        "courier.courier_assignments, courier.parcels, courier.delivery_orders, "
        "courier.courier_zones, courier.courier_profiles, courier.addresses, "
        "courier.service_zones, courier.service_levels, courier.users"
    )
    for name in (
        "check_order_composition_deferred()",
        "validate_order_composition(bigint)",
        "protect_parcels()",
        "protect_order_identity()",
        "protect_service_terms()",
        "protect_courier_zones()",
        "validate_order_status()",
        "record_status_change()",
        "record_row_audit()",
        "assign_courier(bigint,bigint,bigint)",
        "complete_delivery(bigint,bigint,courier.delivery_outcome,text)",
        "release_assignment(bigint,bigint,bigint,bigint)",
        "confirm_pickup(bigint,bigint)",
        "cancel_order(bigint,bigint)",
        "refresh_zone_daily_statistics()",
    ):
        op.execute(f"DROP FUNCTION courier.{name}")
    op.execute(
        "DROP TYPE courier.user_role, courier.order_status, courier.delivery_outcome, "
        "courier.assignment_end_reason, courier.audit_action"
    )
