"""Persist and read assignments."""

from dataclasses import dataclass
from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.common.enums import AssignmentEndReason
from app.common.pagination import RepositoryPage
from app.modules.assignments.models import CourierAssignment
from app.modules.assignments.schemas import AssignmentQuery


@dataclass(slots=True)
class AssignmentRepository:
    """Persist and read assignments."""

    session: AsyncSession

    async def get(self, assignment_id: int) -> CourierAssignment | None:
        """Find an assignment by its identity after a state change."""
        raise NotImplementedError

    async def get_active(
        self, order_id: int, *, for_update: bool = False
    ) -> CourierAssignment | None:
        """Find the current assignment with optional row locking after the parent locks."""
        raise NotImplementedError

    async def get_active_for_courier(self, courier_id: int) -> CourierAssignment | None:
        """Check the courier's current work under its profile lock for command handlers."""
        raise NotImplementedError

    async def has_history(self, order_id: int) -> bool:
        """Check whether an order was ever assigned under its order lock."""
        raise NotImplementedError

    async def list_for_order(
        self, order_id: int, query: AssignmentQuery
    ) -> RepositoryPage[CourierAssignment]:
        """Page and sort assignment history for one order."""
        raise NotImplementedError

    async def list_for_courier(
        self, courier_id: int, query: AssignmentQuery
    ) -> RepositoryPage[CourierAssignment]:
        """Page and sort assignments for one courier."""
        raise NotImplementedError

    async def call_assign_courier(self, order_id: int, courier_id: int, dispatcher_id: int) -> int:
        """Invoke the PostgreSQL assignment operation in the caller's transaction."""
        raise NotImplementedError

    async def close(
        self, assignment: CourierAssignment, reason: AssignmentEndReason, *, ended_at: datetime
    ) -> CourierAssignment:
        """Stage closure of the locked assignment and its end reason."""
        raise NotImplementedError

    async def mark_picked_up(
        self, assignment: CourierAssignment, *, picked_up_at: datetime
    ) -> CourierAssignment:
        """Stage pickup of all parcels on the locked assignment."""
        raise NotImplementedError
