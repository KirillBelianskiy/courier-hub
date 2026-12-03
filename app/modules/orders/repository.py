"""Persist and read orders."""

from dataclasses import dataclass
from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.common.enums import OrderStatus
from app.common.pagination import PageQuery, RepositoryPage
from app.core.security import Actor
from app.modules.orders.models import DeliveryOrder, OrderStatusHistory, Parcel
from app.modules.orders.schemas import OrderQuery, ParcelWrite


@dataclass(slots=True)
class OrderRepository:
    """Persist and read orders."""

    session: AsyncSession

    async def create(
        self,
        *,
        pickup_address_id: int,
        dropoff_address_id: int,
        service_level_id: int,
        created_at: datetime,
        due_at: datetime,
    ) -> DeliveryOrder:
        """Stage a new order header in the same transaction as its parcels."""
        raise NotImplementedError

    async def get(
        self, order_id: int, *, with_route: bool = False, for_update: bool = False
    ) -> DeliveryOrder | None:
        """Read the order, optionally load its addresses and lock only the order row."""
        raise NotImplementedError

    async def get_visible(self, order_id: int, actor: Actor) -> DeliveryOrder | None:
        """Fetch an authorized order with addresses and ordered parcels eagerly loaded."""
        raise NotImplementedError

    async def list_page(self, actor: Actor, query: OrderQuery) -> RepositoryPage[DeliveryOrder]:
        """Page actor-scoped orders with pickup addresses loaded for owner projection."""
        raise NotImplementedError

    async def set_service_level(
        self, order: DeliveryOrder, *, service_level_id: int, due_at: datetime
    ) -> DeliveryOrder:
        """Stage the service level and new deadline before first assignment."""
        raise NotImplementedError

    async def set_status(self, order: DeliveryOrder, status: OrderStatus) -> DeliveryOrder:
        """Stage a status transition to be checked and logged in PostgreSQL."""
        raise NotImplementedError

    async def replace_parcels(self, order_id: int, parcels: list[ParcelWrite]) -> list[Parcel]:
        """Replace parcel rows in request order while the parent order is locked."""
        raise NotImplementedError

    async def list_parcels(self, order_id: int) -> list[Parcel]:
        """Load parcel rows ordered by their saved position."""
        raise NotImplementedError

    async def get_status_history(
        self, order_id: int, query: PageQuery
    ) -> RepositoryPage[OrderStatusHistory]:
        """Page through recorded status transitions ordered by event identity."""
        raise NotImplementedError

    async def set_actor_context(self, actor_id: int) -> None:
        """Set a transaction-local actor for audit and history triggers."""
        raise NotImplementedError

    async def call_validate_order_composition(self, order_id: int) -> None:
        """Invoke the database check for parcel count and total mass."""
        raise NotImplementedError
