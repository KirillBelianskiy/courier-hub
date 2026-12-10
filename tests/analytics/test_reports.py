"""Report scenarios with known expected values."""

import pytest
from sqlalchemy.ext.asyncio import AsyncSession


@pytest.mark.skip(reason="TODO: implement courier performance SQL.")
@pytest.mark.asyncio
async def test_performance_credits_performing_courier(db_session: AsyncSession) -> None:
    """Credit one delivered order to courier B and zero to previously assigned courier A."""
    raise NotImplementedError


@pytest.mark.skip(reason="TODO: implement on-time report SQL.")
@pytest.mark.asyncio
async def test_on_time_percentage_includes_deadline(db_session: AsyncSession) -> None:
    """Return 50 percent for one exact-deadline and one late success in the same group."""
    raise NotImplementedError


@pytest.mark.skip(reason="TODO: implement daily dynamics SQL.")
@pytest.mark.asyncio
async def test_daily_dynamics_fills_missing_days(db_session: AsyncSession) -> None:
    """Refresh, then expect totals 2, 0, 3 and changes null, minus 2, plus 3."""
    raise NotImplementedError


@pytest.mark.skip(reason="TODO: implement courier ranking SQL.")
@pytest.mark.asyncio
async def test_ranking_handles_ties_before_paging(db_session: AsyncSession) -> None:
    """Return dense ranks 1, 1, 2 across equal scores and stable pagination."""
    raise NotImplementedError
