"""Archive address revisions without changing existing identifiers."""

import sqlalchemy as sa
from alembic import op

from app.core.config import get_settings
from migrations.sql_files import run_sql

revision = "0002_address_archiving"
down_revision = "0001_initial_schema"


def upgrade() -> None:
    """Add a nullable archive timestamp, its check and the active address index."""
    op.add_column(
        "addresses", sa.Column("archived_at", sa.DateTime(timezone=True)), schema="courier"
    )
    op.create_check_constraint(
        op.f("ck_addresses_archive_time"),
        "addresses",
        "archived_at IS NULL OR archived_at >= created_at",
        schema="courier",
    )
    op.create_index(
        "ix_addresses_customer_active",
        "addresses",
        ["customer_id", "id"],
        schema="courier",
        postgresql_where=sa.text("archived_at IS NULL"),
    )
    role = '"' + get_settings().db_app_user.replace('"', '""') + '"'
    op.execute(f"GRANT UPDATE (archived_at) ON courier.addresses TO {role}")
    run_sql("0002/protect_address_revision.sql")


def downgrade() -> None:
    """Remove archiving while retaining all saved address revisions."""
    op.execute("DROP TRIGGER protect_address_revision ON courier.addresses")
    op.execute("DROP FUNCTION courier.protect_address_revision()")
    op.drop_index("ix_addresses_customer_active", table_name="addresses", schema="courier")
    op.drop_constraint(
        op.f("ck_addresses_archive_time"), "addresses", type_="check", schema="courier"
    )
    op.drop_column("addresses", "archived_at", schema="courier")
