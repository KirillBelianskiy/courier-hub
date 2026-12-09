"""Persist and read assignments."""

from dataclasses import dataclass

from sqlalchemy import Select, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.pagination import RepositoryPage
from app.db.queries import paginate
from app.modules.assignments.models import CourierAssignment
from app.modules.assignments.schemas import AssignmentQuery


@dataclass(slots=True)
class AssignmentRepository:
    """Persist and read assignments."""

    session: AsyncSession

    async def get(self, assignment_id: int) -> CourierAssignment | None:
        """Find an assignment by its identity after a state change."""
        return await self.session.get(CourierAssignment, assignment_id)

    async def get_active(
        self, order_id: int, *, for_update: bool = False
    ) -> CourierAssignment | None:
        """Find the current assignment with optional row locking after the parent locks."""
        stmt = select(CourierAssignment).where(
            CourierAssignment.order_id == order_id, CourierAssignment.ended_at.is_(None)
        )
        return (
            await self.session.scalars(stmt.with_for_update() if for_update else stmt)
        ).one_or_none()

    async def get_active_for_courier(self, courier_id: int) -> CourierAssignment | None:
        """Check the courier's current work under its profile lock for command handlers."""
        return (
            await self.session.scalars(
                select(CourierAssignment).where(
                    CourierAssignment.courier_id == courier_id,
                    CourierAssignment.ended_at.is_(None),
                )
            )
        ).one_or_none()

    async def has_history(self, order_id: int) -> bool:
        """Check whether an order was ever assigned under its order lock."""
        return bool(
            await self.session.scalar(
                select(
                    select(CourierAssignment.id)
                    .where(CourierAssignment.order_id == order_id)
                    .exists()
                )
            )
        )

    async def list_for_order(
        self, order_id: int, query: AssignmentQuery
    ) -> RepositoryPage[CourierAssignment]:
        """Page and sort assignment history for one order."""
        stmt = select(CourierAssignment).where(CourierAssignment.order_id == order_id)
        return await self._list(stmt, query)

    async def list_for_courier(
        self, courier_id: int, query: AssignmentQuery
    ) -> RepositoryPage[CourierAssignment]:
        """Page and sort assignments for one courier."""
        stmt = select(CourierAssignment).where(CourierAssignment.courier_id == courier_id)
        return await self._list(stmt, query)

    async def call_assign_courier(self, order_id: int, courier_id: int, dispatcher_id: int) -> int:
        """Invoke the PostgreSQL assignment operation in the caller's transaction."""
        result = await self.session.execute(
            text("SELECT courier.assign_courier(:order_id, :courier_id, :dispatcher_id)"),
            {"order_id": order_id, "courier_id": courier_id, "dispatcher_id": dispatcher_id},
        )
        return int(result.scalar_one())

    async def call_release(
        self,
        order_id: int,
        expected_assignment_id: int,
        dispatcher_id: int,
        replacement_id: int | None = None,
    ) -> int:
        """Close the expected assignment and optionally replace it atomically."""
        result = await self.session.execute(
            text("SELECT courier.release_assignment(:order_id, :assignment_id, :actor, :new_id)"),
            {
                "order_id": order_id,
                "assignment_id": expected_assignment_id,
                "actor": dispatcher_id,
                "new_id": replacement_id,
            },
        )
        return int(result.scalar_one())

    async def call_confirm_pickup(self, order_id: int, courier_id: int) -> int:
        """Check ownership and record pickup on the current assignment."""
        result = await self.session.execute(
            text("SELECT courier.confirm_pickup(:order_id, :courier_id)"),
            {"order_id": order_id, "courier_id": courier_id},
        )
        return int(result.scalar_one())

    async def _list(
        self, stmt: Select[tuple[CourierAssignment]], query: AssignmentQuery
    ) -> RepositoryPage[CourierAssignment]:
        if query.active_only:
            stmt = stmt.where(CourierAssignment.ended_at.is_(None))
        sort = {"id": CourierAssignment.id, "assigned_at": CourierAssignment.assigned_at}
        return await paginate(self.session, stmt, query, sort[query.sort], CourierAssignment.id)
