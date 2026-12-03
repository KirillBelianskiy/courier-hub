"""Coordinate orders."""

from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession

from app.common.pagination import Page, PageQuery
from app.core.security import Actor
from app.modules.addresses.repository import AddressRepository
from app.modules.assignments.repository import AssignmentRepository
from app.modules.orders.repository import OrderRepository
from app.modules.orders.schemas import (
    OrderCreate,
    OrderQuery,
    OrderRead,
    OrderStatusRead,
    OrderSummary,
    OrderUpdate,
)
from app.modules.service_levels.repository import ServiceLevelRepository
from app.modules.zones.repository import ZoneRepository


@dataclass(slots=True)
class OrderService:
    """Coordinate orders."""

    session: AsyncSession
    orders: OrderRepository
    addresses: AddressRepository
    service_levels: ServiceLevelRepository
    assignments: AssignmentRepository
    zones: ZoneRepository

    async def create_order(self, actor: Actor, payload: OrderCreate) -> OrderRead:
        """Create an order and its complete parcel list or roll back on failed validation."""
        raise NotImplementedError

    async def get_order(self, actor: Actor, order_id: int) -> OrderRead:
        """Read authorized order details or raise ResourceNotFound."""
        raise NotImplementedError

    async def get_orders(self, actor: Actor, query: OrderQuery) -> Page[OrderSummary]:
        """Page through owned, assigned or dispatcher-visible orders according to role."""
        raise NotImplementedError

    async def update_order(self, actor: Actor, order_id: int, payload: OrderUpdate) -> OrderRead:
        """Replace parcels and service before first assignment or raise StateConflict."""
        raise NotImplementedError

    async def cancel_order(self, actor: Actor, order_id: int) -> OrderSummary:
        """Cancel an owned order before pickup and close its active assignment atomically."""
        raise NotImplementedError

    async def get_order_history(
        self, actor: Actor, order_id: int, query: PageQuery
    ) -> Page[OrderStatusRead]:
        """Read status changes after checking visibility of the order."""
        raise NotImplementedError

    async def validate_order(self, order_id: int) -> None:
        """Run the database composition check on the shared session."""
        raise NotImplementedError
