"""Coordinate couriers."""

from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession

from app.common.pagination import Page
from app.core.security import Actor
from app.modules.auth.service import AuthService
from app.modules.couriers.repository import CourierRepository
from app.modules.couriers.schemas import (
    AvailableCourierQuery,
    CourierCreate,
    CourierQuery,
    CourierRead,
    CourierUpdate,
)
from app.modules.users.repository import UserRepository
from app.modules.zones.repository import ZoneRepository


@dataclass(slots=True)
class CourierService:
    """Coordinate couriers."""

    session: AsyncSession
    couriers: CourierRepository
    users: UserRepository
    zones: ZoneRepository
    auth: AuthService

    async def create_courier(self, actor: Actor, payload: CourierCreate) -> CourierRead:
        """Create the courier account, profile and initial memberships atomically."""
        raise NotImplementedError

    async def get_courier(self, actor: Actor, courier_id: int) -> CourierRead:
        """Read the courier account, profile and zones for a dispatcher."""
        raise NotImplementedError

    async def get_couriers(self, actor: Actor, query: CourierQuery) -> Page[CourierRead]:
        """Page through dispatcher-visible courier profiles."""
        raise NotImplementedError

    async def update_courier(
        self, actor: Actor, courier_id: int, payload: CourierUpdate
    ) -> CourierRead:
        """Update the courier account profile or raise ResourceNotFound."""
        raise NotImplementedError

    async def set_availability(
        self, actor: Actor, courier_id: int, *, is_available: bool
    ) -> CourierRead:
        """Change eligibility for new work while an existing assignment may continue."""
        raise NotImplementedError

    async def assign_zone(self, actor: Actor, courier_id: int, zone_id: int) -> CourierRead:
        """Add an active zone to the courier under the profile lock."""
        raise NotImplementedError

    async def remove_zone(self, actor: Actor, courier_id: int, zone_id: int) -> None:
        """Remove zone coverage while preserving membership required by active work."""
        raise NotImplementedError

    async def get_available_couriers(
        self, actor: Actor, query: AvailableCourierQuery
    ) -> Page[CourierRead]:
        """List eligible couriers and report ResourceNotFound for an unknown order filter."""
        raise NotImplementedError
