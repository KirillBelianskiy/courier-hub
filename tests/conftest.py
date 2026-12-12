"""Create an isolated PostgreSQL database and separate owner and runtime roles."""

import asyncio
import os
import secrets
import sys
from collections.abc import AsyncIterator
from dataclasses import dataclass

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from pydantic import SecretStr
from sqlalchemy import text
from sqlalchemy.engine import URL, make_url
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.pool import NullPool

from app.core.config import Settings, get_settings
from app.main import app


@dataclass(frozen=True)
class DatabaseFixture:
    """Connection URLs and credentials for freshly provisioned test objects."""

    owner: URL
    runtime: URL
    settings: Settings

    async def migrate(self, *command: str) -> None:
        """Run the real Alembic entry point against this disposable database."""
        env = os.environ | {
            "DB_HOST": self.owner.host or "localhost",
            "DB_PORT": str(self.owner.port or 5432),
            "DB_NAME": self.owner.database or "",
            "DB_APP_USER": self.runtime.username or "",
            "DB_MIGRATION_USER": self.owner.username or "",
            "DB_MIGRATION_PASSWORD": self.owner.password or "",
            "CITY_TIMEZONE": self.settings.city_timezone,
        }
        process = await asyncio.create_subprocess_exec(
            sys.executable,
            "-m",
            "alembic",
            *command,
            env=env,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.STDOUT,
        )
        output, _ = await process.communicate()
        assert process.returncode == 0, output.decode()


@pytest_asyncio.fixture
async def test_database(request: pytest.FixtureRequest) -> AsyncIterator[DatabaseFixture]:
    """Provision tools only in a random database, leaving the configured catalog intact."""
    dsn = os.getenv("COURIER_TEST_ADMIN_DSN")
    if not dsn:
        pytest.skip("Set COURIER_TEST_ADMIN_DSN to a disposable PostgreSQL administrator URL")
    admin_url = make_url(dsn).set(drivername="postgresql+asyncpg")
    admin = create_async_engine(admin_url, isolation_level="AUTOCOMMIT", poolclass=NullPool)
    nonce = secrets.token_hex(6)
    suffix = "demo" if getattr(request, "param", None) == "demo" else "test"
    db_name = f"courier_{nonce}_test_{suffix}"
    owner_name = f"ch_owner_{nonce}"
    app_name = f"ch_app_{nonce}"
    owner_password, app_password = secrets.token_hex(24), secrets.token_hex(24)
    owner = admin_url.set(username=owner_name, password=owner_password, database=db_name)
    runtime = admin_url.set(username=app_name, password=app_password, database=db_name)
    settings = Settings(
        db_app_user=app_name,
        db_app_password=SecretStr(app_password),
        db_migration_user=owner_name,
        db_migration_password=SecretStr(owner_password),
        jwt_secret=SecretStr(secrets.token_urlsafe(48)),
        db_host=owner.host or "localhost",
        db_port=owner.port or 5432,
        db_name=db_name,
        city_timezone="Europe/Moscow",
    )
    try:
        async with admin.connect() as conn:
            await conn.exec_driver_sql(
                f"CREATE ROLE {owner_name} LOGIN PASSWORD '{owner_password}'"
            )
            await conn.exec_driver_sql(f"CREATE ROLE {app_name} LOGIN PASSWORD '{app_password}'")
            await conn.exec_driver_sql(f"CREATE DATABASE {db_name} OWNER {owner_name}")
        local_admin = create_async_engine(admin_url.set(database=db_name), poolclass=NullPool)
        try:
            async with local_admin.begin() as conn:
                await conn.exec_driver_sql(f"CREATE SCHEMA courier AUTHORIZATION {owner_name}")
                await conn.exec_driver_sql("REVOKE ALL ON SCHEMA public FROM PUBLIC")
                await conn.exec_driver_sql(f"REVOKE ALL ON DATABASE {db_name} FROM PUBLIC")
                await conn.exec_driver_sql(f"GRANT CONNECT ON DATABASE {db_name} TO {app_name}")
        finally:
            await local_admin.dispose()
        yield DatabaseFixture(owner, runtime, settings)
    finally:
        async with admin.connect() as conn:
            await conn.exec_driver_sql(f"DROP DATABASE IF EXISTS {db_name} WITH (FORCE)")
            await conn.exec_driver_sql(f"DROP ROLE IF EXISTS {app_name}")
            await conn.exec_driver_sql(f"DROP ROLE IF EXISTS {owner_name}")
        await admin.dispose()


@pytest_asyncio.fixture
async def db_engine(test_database: DatabaseFixture) -> AsyncIterator[AsyncEngine]:
    """Run real migrations and supply independent connections as the migration owner."""
    await test_database.migrate("upgrade", "head")
    engine = create_async_engine(test_database.owner, poolclass=NullPool)
    try:
        yield engine
    finally:
        await engine.dispose()


@pytest_asyncio.fixture
async def db_session(db_engine: AsyncEngine) -> AsyncIterator[AsyncSession]:
    """Provide an isolated PostgreSQL session for direct verification."""
    async with async_sessionmaker(db_engine, expire_on_commit=False)() as session:
        yield session


@pytest_asyncio.fixture
async def api_client(
    db_engine: AsyncEngine, test_database: DatabaseFixture
) -> AsyncIterator[AsyncClient]:
    """Use the least-privilege database role in requests to the real ASGI app."""
    engine = create_async_engine(test_database.runtime, poolclass=NullPool)
    app.state.session_factory = async_sessionmaker(engine, expire_on_commit=False)
    app.dependency_overrides[get_settings] = lambda: test_database.settings
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            yield client
    finally:
        app.dependency_overrides.clear()
        app.state.session_factory = None
        await engine.dispose()


@pytest_asyncio.fixture
async def operators(db_engine: AsyncEngine) -> dict[str, int]:
    """Create predictable accounts, a route, a service level and two couriers."""
    from app.modules.auth.service import PASSWORD_HASH
    from tests.sample import DEMO_PASSWORD

    password = PASSWORD_HASH.hash(DEMO_PASSWORD)
    async with db_engine.begin() as conn:
        await conn.execute(
            text("""
                INSERT INTO courier.users(id, email, full_name, password_hash, role)
                VALUES (101, 'customer@example.com', 'Customer', :p, 'CUSTOMER'),
                       (102, 'other@example.com', 'Other Customer', :p, 'CUSTOMER'),
                       (201, 'courier@example.com', 'Courier A', :p, 'COURIER'),
                       (202, 'replacement@example.com', 'Courier B', :p, 'COURIER'),
                       (301, 'dispatcher@example.com', 'Dispatcher A', :p, 'DISPATCHER'),
                       (302, 'dispatch2@example.com', 'Dispatcher B', :p, 'DISPATCHER')
            """),
            {"p": password},
        )
        for statement in (
            "INSERT INTO courier.service_zones(id, code, name) "
            "VALUES (1, 'a', 'North'), (2, 'b', 'South')",
            "ALTER SEQUENCE courier.service_zones_id_seq RESTART WITH 3",
            "INSERT INTO courier.courier_profiles(user_id) VALUES (201), (202)",
            "INSERT INTO courier.courier_zones VALUES (201, 1), (201, 2), (202, 1), (202, 2)",
            "INSERT INTO courier.addresses(id, customer_id, zone_id, street, building) "
            "VALUES (101, 101, 1, 'First Street', '1'), (102, 101, 2, 'Second Street', '2'), "
            "(103, 102, 2, 'Other Street', '1')",
            "INSERT INTO courier.service_levels(id, code, name, max_weight_kg, sla_minutes) "
            "VALUES (101, 'std', 'Standard', 10, 60)",
        ):
            await conn.exec_driver_sql(statement)
    return {
        "customer": 101,
        "courier": 201,
        "replacement": 202,
        "dispatcher": 301,
        "dispatcher2": 302,
    }
