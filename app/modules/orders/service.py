"""Coordinate orders."""

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from sqlalchemy.ext.asyncio import AsyncSession

from app.common.enums import OrderStatus, UserRole
from app.common.pagination import Page, PageQuery, project_page
from app.core.exceptions import (
    BusinessRuleViolation,
    ResourceNotFound,
    StateConflict,
    require_found,
)
from app.core.security import Actor, ensure_role
from app.modules.addresses.models import Address
from app.modules.addresses.repository import AddressRepository
from app.modules.assignments.repository import AssignmentRepository
from app.modules.deliveries.repository import DeliveryRepository
from app.modules.deliveries.schemas import DeliveryAttemptRead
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
    deliveries: DeliveryRepository

    async def create_order(self, actor: Actor, payload: OrderCreate) -> OrderRead:
        """Create an order and its complete parcel list or roll back on failed validation."""
        ensure_role(actor, UserRole.CUSTOMER)
        async with self.session.begin():
            addresses: dict[int, Address] = {}
            for address_id in sorted({payload.pickup_address_id, payload.dropoff_address_id}):
                address = require_found(
                    await self.addresses.get(actor.user_id, address_id, for_update=True)
                )
                if address.archived_at is not None:
                    raise BusinessRuleViolation("Archived address cannot be used for new orders")
                addresses[address_id] = address
            for zone_id in sorted({address.zone_id for address in addresses.values()}):
                zone = require_found(await self.zones.get(zone_id, for_update=True))
                if not zone.is_active:
                    raise BusinessRuleViolation("A route zone is inactive")
            level = require_found(
                await self.service_levels.get(payload.service_level_id, for_update=True)
            )
            if not level.is_active:
                raise BusinessRuleViolation("The service level is inactive")
            await self.orders.set_actor_context(actor.user_id)
            now = datetime.now(UTC)
            order = await self.orders.create(
                pickup_address_id=payload.pickup_address_id,
                dropoff_address_id=payload.dropoff_address_id,
                service_level_id=level.id,
                created_at=now,
                due_at=now + timedelta(minutes=level.sla_minutes),
                recipient_name=payload.recipient_name,
                recipient_phone=payload.recipient_phone,
            )
            await self.orders.replace_parcels(order.id, payload.parcels)
            return await self.get_order(actor, order.id)

    async def get_order(self, actor: Actor, order_id: int) -> OrderRead:
        """Read authorized order details or raise ResourceNotFound."""
        return OrderRead.model_validate(
            require_found(await self.orders.get_visible(order_id, actor))
        )

    async def get_orders(self, actor: Actor, query: OrderQuery) -> Page[OrderSummary]:
        """Page through owned, assigned or dispatcher-visible orders according to role."""
        return project_page(await self.orders.list_page(actor, query), OrderSummary, query)

    async def update_order(self, actor: Actor, order_id: int, payload: OrderUpdate) -> OrderRead:
        """Replace parcels and service before first assignment or raise StateConflict."""
        ensure_role(actor, UserRole.CUSTOMER)
        async with self.session.begin():
            order = require_found(
                await self.orders.get(order_id, with_route=True, for_update=True)
            )
            if order.pickup_address.customer_id != actor.user_id:
                raise ResourceNotFound("Order not found")
            if order.status != OrderStatus.CREATED or await self.assignments.has_history(order_id):
                raise StateConflict("Order composition is frozen")
            level = require_found(
                await self.service_levels.get(payload.service_level_id, for_update=True)
            )
            if not level.is_active:
                raise BusinessRuleViolation("The service level is inactive")
            await self.orders.set_actor_context(actor.user_id)
            await self.orders.set_service_level(
                order,
                service_level_id=level.id,
                due_at=order.created_at + timedelta(minutes=level.sla_minutes),
            )
            await self.orders.replace_parcels(order_id, payload.parcels)
            return await self.get_order(actor, order_id)

    async def cancel_order(self, actor: Actor, order_id: int) -> OrderSummary:
        """Cancel an owned order before pickup and close its active assignment atomically."""
        ensure_role(actor, UserRole.CUSTOMER)
        async with self.session.begin():
            await self.orders.call_cancel_order(order_id, actor.user_id)
            return OrderSummary.model_validate(
                require_found(await self.orders.get_visible(order_id, actor))
            )

    async def get_order_history(
        self, actor: Actor, order_id: int, query: PageQuery
    ) -> Page[OrderStatusRead]:
        """Read status changes after checking visibility of the order."""
        require_found(await self.orders.get_visible(order_id, actor))
        return project_page(
            await self.orders.get_status_history(order_id, query), OrderStatusRead, query
        )

    async def validate_order(self, order_id: int) -> None:
        """Run the database composition check on the shared session."""
        await self.orders.call_validate_order_composition(order_id)

    async def get_order_result(self, actor: Actor, order_id: int) -> DeliveryAttemptRead:
        """Read a terminal outcome for an order visible to the caller."""
        require_found(await self.orders.get_visible(order_id, actor))
        return DeliveryAttemptRead.model_validate(
            require_found(await self.deliveries.get_for_order(order_id), "No terminal outcome")
        )
