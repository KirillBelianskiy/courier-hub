"""Coordinate deliveries."""

from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession

from app.common.enums import DeliveryOutcome, UserRole
from app.common.pagination import Page, project_page
from app.core.exceptions import require_found
from app.core.security import Actor, ensure_role
from app.modules.assignments.repository import AssignmentRepository
from app.modules.assignments.schemas import AssignmentRead
from app.modules.couriers.repository import CourierRepository
from app.modules.deliveries.repository import DeliveryRepository
from app.modules.deliveries.schemas import (
    DeliveryAttemptRead,
    DeliveryFailure,
    DeliveryHistoryQuery,
)
from app.modules.orders.repository import OrderRepository


@dataclass(slots=True)
class DeliveryService:
    """Coordinate deliveries."""

    session: AsyncSession
    deliveries: DeliveryRepository
    orders: OrderRepository
    assignments: AssignmentRepository
    couriers: CourierRepository

    async def confirm_pickup(self, actor: Actor, order_id: int) -> AssignmentRead:
        """Record pickup on the courier's active assignment and move the order to IN_TRANSIT."""
        ensure_role(actor, UserRole.COURIER)
        async with self.session.begin():
            identifier = await self.assignments.call_confirm_pickup(order_id, actor.user_id)
            return AssignmentRead.model_validate(
                require_found(await self.assignments.get(identifier))
            )

    async def complete_delivery(self, actor: Actor, order_id: int) -> DeliveryAttemptRead:
        """Record successful handover and close the assignment in one transaction."""
        return await self._finish(actor, order_id, DeliveryOutcome.DELIVERED, None)

    async def fail_delivery(
        self, actor: Actor, order_id: int, payload: DeliveryFailure
    ) -> DeliveryAttemptRead:
        """Record failure after confirmed return and close the courier's assignment."""
        return await self._finish(actor, order_id, DeliveryOutcome.FAILED, payload.failure_reason)

    async def get_delivery_history(
        self, actor: Actor, query: DeliveryHistoryQuery
    ) -> Page[DeliveryAttemptRead]:
        """List the acting courier's actual delivery outcomes."""
        ensure_role(actor, UserRole.COURIER)
        return project_page(
            await self.deliveries.list_for_courier(actor.user_id, query),
            DeliveryAttemptRead,
            query,
        )

    async def _finish(
        self, actor: Actor, order_id: int, outcome: DeliveryOutcome, reason: str | None
    ) -> DeliveryAttemptRead:
        ensure_role(actor, UserRole.COURIER)
        async with self.session.begin():
            identifier = await self.deliveries.call_complete_delivery(
                order_id, actor.user_id, outcome, reason
            )
            return DeliveryAttemptRead.model_validate(
                require_found(await self.deliveries.get(identifier))
            )
