"""Проверки сохранения данных при миграции и прав прикладной роли."""

import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine
from sqlalchemy.pool import NullPool

from tests.conftest import DatabaseFixture

pytestmark = pytest.mark.asyncio


async def test_address_migration_preserves_existing_rows(test_database: DatabaseFixture) -> None:
    """Обновляет схему с существующим адресом и проверяет сохранение данных при откате."""
    await test_database.migrate("upgrade", "0001_initial_schema")
    owner = create_async_engine(test_database.owner, poolclass=NullPool)
    try:
        async with owner.begin() as conn:
            await conn.exec_driver_sql("""
                INSERT INTO courier.users(id,email,full_name,password_hash,role)
                VALUES (1,'customer@example.com','Customer','!','CUSTOMER')
            """)
            await conn.exec_driver_sql("""
                INSERT INTO courier.service_zones(id,code,name) VALUES (1,'c','Center')
            """)
            await conn.exec_driver_sql("""
                INSERT INTO courier.addresses(id,customer_id,zone_id,street,building)
                VALUES (1,1,1,'Center','4')
            """)
        await test_database.migrate("upgrade", "0003_reporting_indexes")
        await test_database.migrate("upgrade", "head")
        async with owner.connect() as conn:
            result = await conn.execute(
                text("SELECT id, street, archived_at FROM courier.addresses")
            )
            assert tuple(result.one()) == (1, "Center", None)
        await test_database.migrate("check")
        await test_database.migrate("downgrade", "0003_reporting_indexes")
        await test_database.migrate("upgrade", "head")
        await test_database.migrate("downgrade", "0001_initial_schema")
        async with owner.connect() as conn:
            assert (
                await conn.scalar(text("SELECT street FROM courier.addresses WHERE id=1"))
                == "Center"
            )
    finally:
        await owner.dispose()


async def test_application_role_cannot_write_audit_or_create_tables(
    db_engine: AsyncEngine, test_database: DatabaseFixture
) -> None:
    """Проверяет чтение отчётов и запрет DDL, изменения аудита и прямой смены статуса."""
    runtime = create_async_engine(test_database.runtime, poolclass=NullPool)
    try:
        async with runtime.connect() as conn:
            assert await conn.scalar(text("SELECT count(*) FROM courier.v_active_deliveries")) == 0
        for statement in (
            "CREATE TABLE courier.unauthorized(id int)",
            "DELETE FROM courier.audit_log",
            "SELECT * FROM courier.audit_log",
            "DELETE FROM courier.order_status_history",
            "UPDATE courier.courier_assignments SET ended_at = now()",
            "DELETE FROM courier.delivery_attempts",
            "INSERT INTO courier.users(email,full_name,password_hash,role) "
            "VALUES ('admin@example.com','Admin','!','DISPATCHER')",
            "UPDATE courier.users SET is_active = false",
            "UPDATE courier.users SET role = 'DISPATCHER'",
            "CREATE TEMP TABLE unauthorized(id int)",
            "UPDATE courier.delivery_orders SET status = 'FAILED'",
        ):
            with pytest.raises(DBAPIError, match="permission denied"):
                async with runtime.begin() as conn:
                    await conn.exec_driver_sql(statement)
        with pytest.raises(DBAPIError) as forbidden:
            async with runtime.begin() as conn:
                await conn.exec_driver_sql(
                    "SELECT courier.register_account('d@example.com','D','!','DISPATCHER')"
                )
        assert getattr(forbidden.value.orig, "sqlstate", None) == "CH403"
    finally:
        await runtime.dispose()
