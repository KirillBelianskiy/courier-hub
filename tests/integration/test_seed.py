"""Verify an actual batch load into a dedicated demo database."""

from datetime import UTC, datetime

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine, async_sessionmaker

from scripts.bulk_load import DataLoadError
from scripts.generate_data import DatasetScale, GenerationPlan
from scripts.seed import seed_database


@pytest.mark.asyncio
@pytest.mark.parametrize("test_database", ["demo"], indirect=True)
async def test_batch_seed_with_history(db_engine: AsyncEngine) -> None:
    """Load one full dataset and refuse a second load into the populated database."""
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
