"""Coordinate assignments."""

from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession

from app.common.pagination import Page
from app.core.security import Actor
from app.modules.assignments.repository import AssignmentRepository
from app.modules.assignments.schemas import AssignmentQuery, AssignmentRead
from app.modules.couriers.repository import CourierRepository
from app.modules.orders.repository import OrderRepository


@dataclass(slots=True)
class AssignmentService:
    """Coordinate assignments."""

    session: AsyncSession
    assignments: AssignmentRepository
    orders: OrderRepository
    couriers: CourierRepository

    async def assign_courier(self, actor: Actor, order_id: int, courier_id: int) -> AssignmentRead:
        """Reserve a free courier for the order by calling the PostgreSQL function."""
        raise NotImplementedError

    async def unassign_courier(
        self, actor: Actor, order_id: int, expected_assignment_id: int
    ) -> AssignmentRead:
        """Close the expected assignment before pickup and return the order to CREATED."""
        raise NotImplementedError

    async def reassign_courier(
        self, actor: Actor, order_id: int, expected_assignment_id: int, courier_id: int
    ) -> AssignmentRead:
        """Replace the expected assignment atomically or preserve it on conflict."""
        raise NotImplementedError

    async def get_active_assignment(self, actor: Actor, order_id: int) -> AssignmentRead:
        """Read the order's active assignment or raise ResourceNotFound."""
        raise NotImplementedError

    async def get_assignment_history(
        self, actor: Actor, order_id: int, query: AssignmentQuery
    ) -> Page[AssignmentRead]:
        """Page through all assignments of a dispatcher-visible order."""
        raise NotImplementedError

    async def get_courier_assignments(
        self, actor: Actor, query: AssignmentQuery
    ) -> Page[AssignmentRead]:
        """Read the acting courier's assignments according to the supplied history filter."""
        raise NotImplementedError
