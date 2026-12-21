"""Проверки пакетной загрузки в отдельную демонстрационную базу."""

from datetime import UTC, datetime

import pytest
from httpx import AsyncClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine, async_sessionmaker

from scripts import seed
from scripts.bulk_load import DataLoadError
from scripts.generate_data import DatasetScale, GenerationPlan
from scripts.seed import seed_database
from tests.conftest import DatabaseFixture


@pytest.mark.asyncio
@pytest.mark.parametrize("test_database", ["demo"], indirect=True)
async def test_batch_seed_with_history(db_engine: AsyncEngine) -> None:
    """Загружает полный набор и проверяет отказ при повторной загрузке."""
    plan = GenerationPlan(
        scale=DatasetScale.STANDARD,
        seed=42,
        reference_at=datetime(2026, 12, 1, 12, tzinfo=UTC),
    )
    async with async_sessionmaker(db_engine)() as session:
        result = await seed_database(session, plan, batch_size=60)
        assert result.operational_rows >= 1000
        assert result.batch_count > 1
        assert (
            await session.scalar(
                text("SELECT count(DISTINCT status) FROM courier.delivery_orders")
            )
            == 6
        )
        assert (
            await session.scalar(text("SELECT count(*) FROM courier.order_status_history")) > 400
        )
        assert (
            await session.scalar(text("SELECT count(*) FROM courier.mv_zone_daily_statistics")) > 0
        )
        await session.rollback()
        with pytest.raises(DataLoadError, match="must be empty"):
            await seed_database(session, plan, batch_size=60)


@pytest.mark.asyncio
@pytest.mark.parametrize("test_database", ["demo"], indirect=True)
async def test_bad_batch_rolls_back_all_tables(db_engine: AsyncEngine) -> None:
    """Проверяет откат предыдущих пакетов и записей триггеров при нарушении уникальности."""
    from scripts.bulk_load import bulk_load_data
    from scripts.generate_data import generate_dataset

    plan = GenerationPlan(
        scale=DatasetScale.STANDARD, seed=42, reference_at=datetime(2026, 12, 1, tzinfo=UTC)
    )
    data = generate_dataset(plan)
    data.parcels[-1].id = data.parcels[0].id
    async with async_sessionmaker(db_engine)() as session:
        with pytest.raises(DataLoadError, match="parcels .*23505"):
            await bulk_load_data(session, data, batch_size=50)
    async with db_engine.connect() as conn:
        for table in ("users", "delivery_orders", "parcels", "audit_log", "order_status_history"):
            assert await conn.scalar(text(f"SELECT count(*) FROM courier.{table}")) == 0


@pytest.mark.asyncio
@pytest.mark.parametrize("test_database", ["demo"], indirect=True)
async def test_repeat_http_demonstration(db_engine: AsyncEngine, api_client: AsyncClient) -> None:
    """Дважды запускает демонстрационный HTTP-сценарий на временной заполненной базе."""
    from pydantic import SecretStr

    from scripts.demo import demonstrate
    from tests.sample import DEMO_PASSWORD

    plan = GenerationPlan(
        scale=DatasetScale.STANDARD, seed=42, reference_at=datetime(2026, 12, 1, tzinfo=UTC)
    )
    async with async_sessionmaker(db_engine)() as session:
        await seed_database(session, plan, demo_password=SecretStr(DEMO_PASSWORD))
    for _ in range(2):
        await demonstrate(api_client, DEMO_PASSWORD, "Europe/Moscow")


@pytest.mark.asyncio
@pytest.mark.parametrize("test_database", ["demo"], indirect=True)
async def test_seed_if_empty(
    test_database: DatabaseFixture, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Загружает пустую базу один раз и пропускает повторный импорт."""
    await test_database.migrate("upgrade", "head")
    monkeypatch.setattr(seed, "get_settings", lambda: test_database.settings)
    plan = GenerationPlan(
        scale=DatasetScale.STANDARD,
        seed=42,
        reference_at=datetime(2026, 12, 1, 12, tzinfo=UTC),
    )
    result = await seed.run(plan, 1000, if_empty=True)
    assert result is not None and result.operational_rows >= 1000
    assert await seed.run(plan, 1000, if_empty=True) is None
