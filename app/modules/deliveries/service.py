"""Coordinate deliveries."""

from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession

from app.common.pagination import Page
from app.core.security import Actor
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
        raise NotImplementedError

    async def complete_delivery(self, actor: Actor, order_id: int) -> DeliveryAttemptRead:
        """Record successful handover and close the assignment in one transaction."""
        raise NotImplementedError

    async def fail_delivery(
        self, actor: Actor, order_id: int, payload: DeliveryFailure
    ) -> DeliveryAttemptRead:
        """Record failure after confirmed return and close the courier's assignment."""
        raise NotImplementedError

    async def get_delivery_history(
        self, actor: Actor, query: DeliveryHistoryQuery
    ) -> Page[DeliveryAttemptRead]:
        """List the acting courier's actual delivery outcomes."""
        raise NotImplementedError
