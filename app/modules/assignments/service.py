"""Coordinate assignments."""

from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession

from app.common.enums import UserRole
from app.common.pagination import Page, project_page
from app.core.exceptions import require_found
from app.core.security import Actor, ensure_role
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
        ensure_role(actor, UserRole.DISPATCHER)
        async with self.session.begin():
            identifier = await self.assignments.call_assign_courier(
                order_id, courier_id, actor.user_id
            )
            return AssignmentRead.model_validate(
                require_found(await self.assignments.get(identifier))
            )

    async def unassign_courier(
        self, actor: Actor, order_id: int, expected_assignment_id: int
    ) -> AssignmentRead:
        """Close the expected assignment before pickup and return the order to CREATED."""
        ensure_role(actor, UserRole.DISPATCHER)
        async with self.session.begin():
            identifier = await self.assignments.call_release(
                order_id, expected_assignment_id, actor.user_id
            )
            return AssignmentRead.model_validate(
                require_found(await self.assignments.get(identifier))
            )

    async def reassign_courier(
        self, actor: Actor, order_id: int, expected_assignment_id: int, courier_id: int
    ) -> AssignmentRead:
        """Replace the expected assignment atomically or preserve it on conflict."""
        ensure_role(actor, UserRole.DISPATCHER)
        async with self.session.begin():
            identifier = await self.assignments.call_release(
                order_id, expected_assignment_id, actor.user_id, courier_id
            )
            return AssignmentRead.model_validate(
                require_found(await self.assignments.get(identifier))
            )

    async def get_active_assignment(self, actor: Actor, order_id: int) -> AssignmentRead:
        """Read the order's active assignment or raise ResourceNotFound."""
        ensure_role(actor, UserRole.DISPATCHER)
        return AssignmentRead.model_validate(
            require_found(await self.assignments.get_active(order_id))
        )

    async def get_assignment_history(
        self, actor: Actor, order_id: int, query: AssignmentQuery
    ) -> Page[AssignmentRead]:
        """Page through all assignments of a dispatcher-visible order."""
        ensure_role(actor, UserRole.DISPATCHER)
        require_found(await self.orders.get(order_id))
        return project_page(
            await self.assignments.list_for_order(order_id, query), AssignmentRead, query
        )

    async def get_courier_assignments(
        self, actor: Actor, query: AssignmentQuery
    ) -> Page[AssignmentRead]:
        """Read the acting courier's assignments according to the supplied history filter."""
        ensure_role(actor, UserRole.COURIER)
        return project_page(
            await self.assignments.list_for_courier(actor.user_id, query), AssignmentRead, query
        )
