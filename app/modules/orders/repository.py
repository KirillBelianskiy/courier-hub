"""Persist and read orders."""

from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import Select, delete, select, text
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.common.enums import UserRole
from app.common.pagination import PageQuery, RepositoryPage
from app.core.exceptions import ResourceNotFound
from app.core.security import Actor
from app.db.queries import paginate
from app.modules.addresses.models import Address
from app.modules.assignments.models import CourierAssignment
from app.modules.orders.models import DeliveryOrder, OrderStatusHistory, Parcel
from app.modules.orders.schemas import OrderQuery, ParcelWrite
from app.modules.zones.models import ServiceZone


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
        recipient_name: str,
        recipient_phone: str,
    ) -> DeliveryOrder:
        """Stage a new order header in the same transaction as its parcels."""
        order = DeliveryOrder(
            pickup_address_id=pickup_address_id,
            dropoff_address_id=dropoff_address_id,
            service_level_id=service_level_id,
            created_at=created_at,
            due_at=due_at,
            recipient_name=recipient_name,
            recipient_phone=recipient_phone,
        )
        self.session.add(order)
        await self.session.flush()
        return order

    async def lock_route(self, customer_id: int, pickup: int, dropoff: int) -> None:
        """Lock owned addresses and zones in ID order before reading the service level."""
        ids = {pickup, dropoff}
        rows = (
            await self.session.execute(
                select(Address.id, Address.zone_id)
                .where(Address.customer_id == customer_id, Address.id.in_(ids))
                .order_by(Address.id)
                .with_for_update(read=True)
            )
        ).all()
        if len(rows) != len(ids):
            raise ResourceNotFound("Address not found")
        # The insert trigger checks archive and zone activity under these shared locks.
        await self.session.execute(
            select(ServiceZone.id)
            .where(ServiceZone.id.in_({row.zone_id for row in rows}))
            .order_by(ServiceZone.id)
            .with_for_update(read=True)
        )

    async def get(self, order_id: int) -> DeliveryOrder | None:
        """Read a header for dispatcher history."""
        return await self.session.get(DeliveryOrder, order_id)

    async def lock_owned(self, order_id: int, customer_id: int) -> DeliveryOrder | None:
        """Lock only an owned order, keeping inaccessible orders invisible."""
        return (
            await self.session.scalars(
                select(DeliveryOrder)
                .where(
                    DeliveryOrder.id == order_id,
                    DeliveryOrder.pickup_address.has(Address.customer_id == customer_id),
                )
                .with_for_update()
            )
        ).one_or_none()

    async def has_assignments(self, order_id: int) -> bool:
        """Check history in a fresh statement after acquiring the order lock."""
        return bool(
            await self.session.scalar(
                select(
                    select(CourierAssignment.id)
                    .where(CourierAssignment.order_id == order_id)
                    .exists()
                )
            )
        )

    async def get_visible(self, order_id: int, actor: Actor) -> DeliveryOrder | None:
        """Fetch an authorized order with addresses and ordered parcels eagerly loaded."""
        stmt = (
            select(DeliveryOrder)
            .where(DeliveryOrder.id == order_id)
            .options(
                selectinload(DeliveryOrder.pickup_address),
                selectinload(DeliveryOrder.dropoff_address),
                selectinload(DeliveryOrder.parcels),
            )
            .execution_options(populate_existing=True)
        )
        return (await self.session.scalars(self._visible(stmt, actor))).one_or_none()

    async def list_page(self, actor: Actor, query: OrderQuery) -> RepositoryPage[DeliveryOrder]:
        """Page actor-scoped orders with pickup addresses loaded for owner projection."""
        stmt = self._visible(select(DeliveryOrder), actor).options(
            selectinload(DeliveryOrder.pickup_address)
        )
        if query.status is not None:
            stmt = stmt.where(DeliveryOrder.status == query.status)
        if query.destination_zone_id is not None:
            stmt = stmt.where(
                DeliveryOrder.dropoff_address.has(Address.zone_id == query.destination_zone_id)
            )
        if query.service_level_id is not None:
            stmt = stmt.where(DeliveryOrder.service_level_id == query.service_level_id)
        sort = {
            "id": DeliveryOrder.id,
            "created_at": DeliveryOrder.created_at,
            "due_at": DeliveryOrder.due_at,
        }
        return await paginate(self.session, stmt, query, sort[query.sort], DeliveryOrder.id)

    async def replace_parcels(self, order_id: int, parcels: list[ParcelWrite]) -> list[Parcel]:
        """Replace parcel rows in request order while the parent order is locked."""
        await self.session.execute(delete(Parcel).where(Parcel.order_id == order_id))
        rows = [
            Parcel(order_id=order_id, position=position, **p.model_dump())
            for position, p in enumerate(parcels, 1)
        ]
        self.session.add_all(rows)
        await self.session.flush()
        return rows

    async def get_status_history(
        self, order_id: int, query: PageQuery
    ) -> RepositoryPage[OrderStatusHistory]:
        """Page through recorded status transitions ordered by event identity."""
        stmt = select(OrderStatusHistory).where(OrderStatusHistory.order_id == order_id)
        return await paginate(self.session, stmt, query, OrderStatusHistory.id)

    async def set_actor_context(self, actor_id: int) -> None:
        """Set a transaction-local actor for audit and history triggers."""
        await self.session.execute(
            text("SELECT set_config('courier.actor_id', :actor, true)"), {"actor": str(actor_id)}
        )

    async def call_cancel_order(self, order_id: int, customer_id: int) -> None:
        """Cancel the owned order and release any active assignment."""
        await self.session.execute(
            text("SELECT courier.cancel_order(:o, :c)"), {"o": order_id, "c": customer_id}
        )

    def _visible(
        self, statement: Select[tuple[DeliveryOrder]], actor: Actor
    ) -> Select[tuple[DeliveryOrder]]:
        if actor.role == UserRole.CUSTOMER:
            return statement.where(
                DeliveryOrder.pickup_address.has(Address.customer_id == actor.user_id)
            )
        if actor.role == UserRole.COURIER:
            return statement.where(
                DeliveryOrder.assignments.any(
                    (CourierAssignment.courier_id == actor.user_id)
                    & (
                        CourierAssignment.ended_at.is_(None)
                        | CourierAssignment.delivery_attempt.has()
                    )
                )
            )
        return statement
