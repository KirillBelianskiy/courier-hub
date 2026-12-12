"""Load reproducible datasets atomically in dedicated databases."""

from collections import defaultdict
from collections.abc import Iterator
from dataclasses import dataclass
from itertools import batched
from typing import Any

from sqlalchemy import func, insert, select, text, update
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.enums import AssignmentEndReason, DeliveryOutcome, OrderStatus
from app.db.models import (
    Address,
    Base,
    CourierAssignment,
    CourierProfile,
    CourierZone,
    DeliveryAttempt,
    DeliveryOrder,
    Parcel,
    ServiceLevel,
    ServiceZone,
    User,
)
from scripts.generate_data import GeneratedDataset, dataset_row_count


@dataclass(frozen=True, slots=True)
class LoadResult:
    """Summarize committed rows and processed batches."""

    operational_rows: int
    batch_count: int


class DataLoadError(Exception):
    """Report the failing phase or batch after rolling back the import."""


def assignment_batches(
    assignments: list[CourierAssignment], batch_size: int
) -> Iterator[tuple[CourierAssignment, ...]]:
    """Schedule each reservation after both its courier and order predecessors."""
    waves: dict[int, list[CourierAssignment]] = defaultdict(list)
    next_courier: dict[int, int] = defaultdict(int)
    next_order: dict[int, int] = defaultdict(int)
    for row in sorted(assignments, key=lambda item: (item.assigned_at, item.id)):
        wave = max(next_courier[row.courier_id], next_order[row.order_id])
        waves[wave].append(row)
        next_courier[row.courier_id] = next_order[row.order_id] = wave + 1
    for wave in sorted(waves):
        yield from batched(waves[wave], batch_size)


async def finish_import(session: AsyncSession) -> None:
    """Restart identity sequences transactionally after explicit IDs and refresh totals."""
    for model in (
        User,
        ServiceZone,
        ServiceLevel,
        Address,
        DeliveryOrder,
        Parcel,
        CourierAssignment,
        DeliveryAttempt,
    ):
        table = f"courier.{model.__tablename__}"
        next_id = await session.scalar(text(f"SELECT coalesce(max(id), 0) + 1 FROM {table}"))
        await session.execute(text(f"ALTER SEQUENCE {table}_id_seq RESTART WITH {int(next_id)}"))
    await session.execute(text("SELECT courier.refresh_zone_daily_statistics()"))


async def bulk_load_data(
    session: AsyncSession, dataset: GeneratedDataset, *, batch_size: int = 1_000
) -> LoadResult:
    """Load into an empty database ending in _demo or _load and replay order transitions."""
    if not 1 <= batch_size <= 5_000:
        raise DataLoadError("Batch size must be between 1 and 5000")
    batches = 0
    phase = "preflight"

    async def insert_rows(model: type[Base], rows: list[dict[str, Any]]) -> None:
        nonlocal batches
        if rows:
            await session.execute(
                insert(model).execution_options(render_nulls=True),
                rows,
            )
            batches += 1

    def data(row: Base) -> dict[str, Any]:
        return {column.key: getattr(row, column.key) for column in row.__table__.columns}

    async def stage(ids: list[int], status: OrderStatus) -> None:
        if ids:
            await session.execute(
                update(DeliveryOrder).where(DeliveryOrder.id.in_(ids)).values(status=status)
            )

    async def replay(
        group: tuple[CourierAssignment, ...], attempts: dict[int, DeliveryAttempt]
    ) -> None:
        await insert_rows(
            CourierAssignment,
            [
                data(a) | {"picked_up_at": None, "ended_at": None, "end_reason": None}
                for a in group
            ],
        )
        await stage([a.order_id for a in group], OrderStatus.ASSIGNED)
        picked = [a for a in group if a.picked_up_at is not None]
        if picked:
            await session.execute(
                update(CourierAssignment),
                [{"id": a.id, "picked_up_at": a.picked_up_at} for a in picked],
            )
            await stage([a.order_id for a in picked], OrderStatus.IN_TRANSIT)
        await insert_rows(
            DeliveryAttempt, [data(attempts[a.id]) for a in group if a.id in attempts]
        )
        closed = [a for a in group if a.ended_at is not None]
        if closed:
            await session.execute(
                update(CourierAssignment),
                [{"id": a.id, "ended_at": a.ended_at, "end_reason": a.end_reason} for a in closed],
            )
        await stage(
            [a.order_id for a in closed if a.end_reason == AssignmentEndReason.REASSIGNED],
            OrderStatus.CREATED,
        )
        await stage(
            [a.order_id for a in closed if a.end_reason == AssignmentEndReason.CANCELLED],
            OrderStatus.CANCELLED,
        )
        for outcome in DeliveryOutcome:
            await stage(
                [
                    a.order_id
                    for a in closed
                    if a.id in attempts and attempts[a.id].outcome == outcome
                ],
                OrderStatus(outcome.value),
            )

    try:
        async with session.begin():
            db_name = await session.scalar(text("SELECT current_database()"))
            if not isinstance(db_name, str) or not db_name.endswith(("_demo", "_load")):
                raise DataLoadError("Seed only a dedicated database ending in _demo or _load")
            await session.execute(text("SELECT pg_advisory_xact_lock(146052127, 2)"))
            operational_tables = (
                User,
                ServiceZone,
                ServiceLevel,
                CourierProfile,
                CourierZone,
                Address,
                DeliveryOrder,
                Parcel,
                CourierAssignment,
                DeliveryAttempt,
            )
            for model in operational_tables:
                if await session.scalar(select(model).limit(1)) is not None:
                    raise DataLoadError("The seed database must be empty")
            for model, rows in (
                (User, dataset.users),
                (ServiceZone, dataset.zones),
                (ServiceLevel, dataset.service_levels),
                (CourierProfile, dataset.couriers),
                (CourierZone, dataset.courier_zones),
                (Address, dataset.addresses),
                (DeliveryOrder, dataset.orders),
                (Parcel, dataset.parcels),
            ):
                phase = model.__tablename__
                for batch in batched(rows, batch_size):
                    values = [data(row) for row in batch]
                    if model is DeliveryOrder:
                        for header in values:
                            header["status"] = OrderStatus.CREATED
                    await insert_rows(model, values)
            phase = "order lifecycle"
            await session.execute(text("SET CONSTRAINTS ALL IMMEDIATE"))
            attempts = {attempt.assignment_id: attempt for attempt in dataset.attempts}
            for group in assignment_batches(dataset.assignments, batch_size):
                await replay(group, attempts)
            assigned = {a.order_id for a in dataset.assignments}
            cancelled = [
                o.id
                for o in dataset.orders
                if o.status == OrderStatus.CANCELLED and o.id not in assigned
            ]
            for offset in range(0, len(cancelled), batch_size):
                await stage(cancelled[offset : offset + batch_size], OrderStatus.CANCELLED)
            # For synthetic cancellations without an assignment there is no ended_at.
            # Keep their business time reproducible, while audit retains actual import time.
            await session.execute(
                text("""
                UPDATE courier.order_status_history h
                SET changed_at = o.created_at + interval '5 minutes'
                FROM courier.delivery_orders o
                WHERE o.id=h.order_id AND h.previous_status='CREATED' AND h.new_status='CANCELLED'
            """)
            )
            phase = "sequence synchronization and statistics refresh"
            await finish_import(session)
            phase = "committed row count check"
            actual = 0
            for model in operational_tables:
                actual += int(await session.scalar(select(func.count()).select_from(model)))
            if actual != dataset_row_count(dataset):
                raise DataLoadError("Unexpected operational row count, import rolled back")
    except SQLAlchemyError as exc:
        sqlstate = getattr(getattr(exc, "orig", None), "sqlstate", "unknown")
        raise DataLoadError(
            f"Import failed during {phase} (SQLSTATE {sqlstate}); transaction rolled back"
        ) from exc
    return LoadResult(actual, batches)
