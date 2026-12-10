"""Persist and read couriers."""

from dataclasses import dataclass

from sqlalchemy import delete, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.common.pagination import RepositoryPage
from app.core.exceptions import require_found
from app.db.queries import paginate
from app.modules.addresses.models import Address
from app.modules.assignments.models import CourierAssignment
from app.modules.couriers.models import CourierProfile, CourierZone
from app.modules.couriers.schemas import AvailableCourierQuery, CourierQuery
from app.modules.orders.models import DeliveryOrder
from app.modules.users.models import User


@dataclass(slots=True)
class CourierRepository:
    """Persist and read couriers."""

    session: AsyncSession

    async def create(self, user_id: int, *, is_available: bool = True) -> CourierProfile:
        """Stage a courier profile for an existing courier account."""
        courier = CourierProfile(user_id=user_id, is_available=is_available)
        self.session.add(courier)
        await self.session.flush()
        return courier

    async def get(
        self, courier_id: int, *, with_details: bool = False, for_update: bool = False
    ) -> CourierProfile | None:
        """Fetch a profile with optional account and zone loading or a profile row lock."""
        stmt = select(CourierProfile).where(CourierProfile.user_id == courier_id)
        if with_details:
            stmt = stmt.options(
                selectinload(CourierProfile.user), selectinload(CourierProfile.zones)
            )
            stmt = stmt.execution_options(populate_existing=True)
        if for_update:
            stmt = stmt.with_for_update()
        return (await self.session.scalars(stmt)).one_or_none()

    async def list_page(self, query: CourierQuery) -> RepositoryPage[CourierProfile]:
        """Load and page courier profiles and their accounts and zones."""
        stmt = (
            select(CourierProfile)
            .join(User)
            .options(selectinload(CourierProfile.user), selectinload(CourierProfile.zones))
        )
        if query.zone_id is not None:
            stmt = stmt.where(CourierProfile.zone_links.any(CourierZone.zone_id == query.zone_id))
        if query.is_available is not None:
            stmt = stmt.where(CourierProfile.is_available == query.is_available)
        if query.is_active is not None:
            stmt = stmt.where(User.is_active == query.is_active)
        sort = {"user_id": CourierProfile.user_id, "full_name": User.full_name}
        return await paginate(self.session, stmt, query, sort[query.sort], CourierProfile.user_id)

    async def set_availability(
        self, courier: CourierProfile, *, is_available: bool
    ) -> CourierProfile:
        """Stage the preference for accepting new assignments."""
        courier.is_available = is_available
        return courier

    async def list_zone_ids(self, courier_id: int) -> list[int]:
        """Read the service zone IDs for a courier."""
        return list(
            await self.session.scalars(
                select(CourierZone.zone_id)
                .where(CourierZone.courier_id == courier_id)
                .order_by(CourierZone.zone_id)
            )
        )

    async def add_zone(self, courier_id: int, zone_id: int) -> CourierZone:
        """Stage membership in a service zone."""
        stmt = (
            insert(CourierZone)
            .values(courier_id=courier_id, zone_id=zone_id)
            .on_conflict_do_nothing()
        )
        await self.session.execute(stmt)
        return require_found(await self.session.get(CourierZone, (courier_id, zone_id)))

    async def remove_zone(self, courier_id: int, zone_id: int) -> None:
        """Delete a courier-zone link while retaining historical assignments."""
        await self.session.execute(
            delete(CourierZone).where(
                CourierZone.courier_id == courier_id, CourierZone.zone_id == zone_id
            )
        )

    async def has_active_assignment(self, courier_id: int) -> bool:
        """Check for an assignment without an end timestamp."""
        exists = (
            select(CourierAssignment.id)
            .where(
                CourierAssignment.courier_id == courier_id, CourierAssignment.ended_at.is_(None)
            )
            .exists()
        )
        return bool(await self.session.scalar(select(exists)))

    async def list_available(self, query: AvailableCourierQuery) -> RepositoryPage[CourierProfile]:
        """List eligible candidates using availability, assignment and optional route filters."""
        stmt = (
            select(CourierProfile)
            .join(User)
            .options(selectinload(CourierProfile.user), selectinload(CourierProfile.zones))
            .where(
                User.is_active.is_(True),
                CourierProfile.is_available.is_(True),
                ~CourierProfile.assignments.any(CourierAssignment.ended_at.is_(None)),
            )
        )
        if query.order_id is not None:
            order = require_found(await self.session.get(DeliveryOrder, query.order_id))
            zone_ids = await self.session.scalars(
                select(Address.zone_id).where(
                    Address.id.in_((order.pickup_address_id, order.dropoff_address_id))
                )
            )
            for zone_id in set(zone_ids):
                stmt = stmt.where(CourierProfile.zone_links.any(CourierZone.zone_id == zone_id))
        sort = {"user_id": CourierProfile.user_id, "full_name": User.full_name}
        return await paginate(self.session, stmt, query, sort[query.sort], CourierProfile.user_id)

    async def is_zone_required_by_active_assignment(self, courier_id: int, zone_id: int) -> bool:
        """Check active pickup and drop-off coverage while the courier profile is locked."""
        needed = (
            select(CourierAssignment.id)
            .join(DeliveryOrder, DeliveryOrder.id == CourierAssignment.order_id)
            .where(
                CourierAssignment.courier_id == courier_id,
                CourierAssignment.ended_at.is_(None),
                select(Address.id)
                .where(
                    Address.id.in_(
                        (DeliveryOrder.pickup_address_id, DeliveryOrder.dropoff_address_id)
                    ),
                    Address.zone_id == zone_id,
                )
                .exists(),
            )
            .exists()
        )
        return bool(await self.session.scalar(select(needed)))
