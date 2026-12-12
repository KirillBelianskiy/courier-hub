"""Check reports against small, exact control sets in PostgreSQL."""

from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.analytics.repository import AnalyticsRepository
from app.modules.analytics.schemas import CourierRankingQuery, ReportPeriod
from tests.sample import assignment, insert_order

pytestmark = pytest.mark.asyncio
FIRST = datetime(2026, 11, 20, 12, tzinfo=UTC)


async def terminal(
    session: AsyncSession,
    finished: datetime,
    *,
    courier_id: int = 201,
    prior_courier: int | None = None,
    late: bool = False,
    failed: bool = False,
) -> None:
    """Complete a controlled historical delivery while using the real state machine."""
    due = finished - timedelta(minutes=10) if late else finished
    order = await insert_order(session, due_at=due)
    if prior_courier is None:
        active = await assignment(session, order, courier_id)
    else:
        previous = await assignment(session, order, prior_courier)
        result = await session.execute(
            text("SELECT courier.release_assignment(:o, :a, 301, :c)"),
            {"o": order, "a": previous, "c": courier_id},
        )
        active = int(result.scalar_one())
    await session.execute(
        text("SELECT courier.confirm_pickup(:o, :c)"), {"o": order, "c": courier_id}
    )
    await session.execute(
        text("""
        SELECT courier.complete_delivery(
            :o, :c, CAST(:outcome AS courier.delivery_outcome), :reason
        )
    """),
        {
            "o": order,
            "c": courier_id,
            "outcome": "FAILED" if failed else "DELIVERED",
            "reason": "Refused" if failed else None,
        },
    )
    # Shift the entire closed interval together so a test clock before FIRST also works.
    await session.execute(
        text("""
            UPDATE courier.courier_assignments
               SET assigned_at = :assigned, picked_up_at = :picked, ended_at = :finished
             WHERE id = :id
        """),
        {
            "id": active,
            "assigned": finished - timedelta(minutes=30),
            "picked": finished - timedelta(minutes=20),
            "finished": finished,
        },
    )
    await session.execute(
        text("""
        UPDATE courier.delivery_attempts SET finished_at = :t WHERE order_id = :o
    """),
        {"t": finished, "o": order},
    )


def report_period() -> ReportPeriod:
    """Select three complete UTC days, starting at the control set's first day."""
    return ReportPeriod(date_from=FIRST.date(), date_to=(FIRST + timedelta(days=3)).date())


async def test_performance_credits_performing_courier(
    db_session: AsyncSession, operators: dict[str, int]
) -> None:
    """Credit the completed order only to its final courier after reassignment."""
    async with db_session.begin():
        await terminal(db_session, FIRST, courier_id=202, prior_courier=201)
    result = await AnalyticsRepository(db_session).get_courier_performance(
        report_period(), city_timezone="UTC"
    )
    assert [(item.courier_id, item.successful) for item in result.items] == [(201, 0), (202, 1)]


async def test_on_time_percentage_includes_deadline(
    db_session: AsyncSession, operators: dict[str, int]
) -> None:
    """One exact-deadline and one late success yield exactly 50 percent."""
    async with db_session.begin():
        await terminal(db_session, FIRST)
        await terminal(db_session, FIRST + timedelta(hours=1), late=True)
    result = await AnalyticsRepository(db_session).get_on_time_delivery_statistics(
        report_period(), city_timezone="UTC"
    )
    assert [(x.delivered, x.on_time, x.on_time_pct) for x in result.items] == [
        (2, 1, Decimal("50.00"))
    ]


async def test_daily_dynamics_fills_missing_days(
    db_session: AsyncSession, operators: dict[str, int]
) -> None:
    """Fill an empty day and use the previous calendar day for deltas."""
    async with db_session.begin():
        for offset in (0, 0, 2, 2, 2):
            await terminal(db_session, FIRST + timedelta(days=offset))
        await AnalyticsRepository(db_session).refresh_materialized_views()
    result = await AnalyticsRepository(db_session).get_daily_delivery_dynamics(report_period())
    assert [item.total for item in result.items] == [2, 0, 3]
    assert [item.change_from_previous_day for item in result.items] == [None, -2, 3]
    assert [item.running_total for item in result.items] == [2, 2, 5]


async def test_ranking_handles_ties_before_paging(
    db_session: AsyncSession, operators: dict[str, int]
) -> None:
    """Compute shared ranks across the full result before applying pagination."""
    async with db_session.begin():
        for courier_id in (201, 202):
            await terminal(db_session, FIRST, courier_id=courier_id)
    period = report_period()
    query = CourierRankingQuery(
        date_from=period.date_from, date_to=period.date_to, min_attempts=1, limit=1, offset=1
    )
    report = await AnalyticsRepository(db_session).get_courier_ranking(query, city_timezone="UTC")
    assert report.total == 2
    assert [(entry.rank, entry.courier_id) for entry in report.items] == [(1, 202)]


async def test_as_of_only_changes_elapsed_time_and_overdue(
    db_session: AsyncSession, operators: dict[str, int]
) -> None:
    """Keep live rows even for a deadline comparison before order creation."""
    from app.modules.analytics.schemas import OperationsQuery, ZoneWorkloadQuery

    async with db_session.begin():
        order = await insert_order(db_session, due_at=FIRST)
    reports = AnalyticsRepository(db_session)
    for minutes, overdue, waiting in [(-90, False, 0), (0, False, 60), (30, True, 90)]:
        instant = FIRST + timedelta(minutes=minutes)
        pending = await reports.get_pending_orders(OperationsQuery(as_of=instant))
        [row] = pending.items
        assert (row.id, row.is_overdue, row.waiting_minutes) == (order, overdue, Decimal(waiting))
        load = await reports.get_zone_workload(
            ZoneWorkloadQuery(as_of=instant, destination_zone_id=2)
        )
        [zone] = load.items
        assert (zone.open_orders, zone.overdue_orders, zone.available_couriers) == (
            1,
            int(overdue),
            2,
        )
    await assignment(db_session, order)
    assert (await reports.get_pending_orders(OperationsQuery(as_of=FIRST))).total == 0
    active = await reports.get_active_deliveries(OperationsQuery(as_of=FIRST))
    assert [(r.id, r.is_overdue) for r in active.items] == [(order, False)]


async def test_city_midnight_and_refresh_boundary(
    db_session: AsyncSession, operators: dict[str, int]
) -> None:
    """Include the left boundary in Moscow and refresh the cached calendar explicitly."""
    start = FIRST.replace(hour=21)
    period = ReportPeriod(
        date_from=start.date() + timedelta(days=1), date_to=start.date() + timedelta(days=2)
    )
    repo = AnalyticsRepository(db_session)
    async with db_session.begin():
        await terminal(db_session, start)
        await terminal(db_session, start + timedelta(days=1), failed=True)
        live = await repo.get_average_delivery_time(period, city_timezone="Europe/Moscow")
        assert [(r.delivered, r.average_minutes) for r in live.items] == [(1, Decimal(60))]
        assert (await repo.get_daily_delivery_dynamics(period)).items[0].total == 0
        await repo.refresh_materialized_views()
        [day] = (await repo.get_daily_delivery_dynamics(period)).items
        assert (day.successful, day.failed) == (1, 0)
        lifetime = await repo.get_lifetime_performance(period)
        assert [(r.successful, r.failed, r.success_pct) for r in lifetime.items] == [
            (1, 1, Decimal(50)),
            (0, 0, Decimal(0)),
        ]
