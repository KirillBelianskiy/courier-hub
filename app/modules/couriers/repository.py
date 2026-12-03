"""Persist and read couriers."""

from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession

from app.common.pagination import RepositoryPage
from app.modules.couriers.models import CourierProfile, CourierZone
from app.modules.couriers.schemas import AvailableCourierQuery, CourierQuery


@dataclass(slots=True)
class CourierRepository:
    """Persist and read couriers."""

    session: AsyncSession

    async def create(self, user_id: int, *, is_available: bool = True) -> CourierProfile:
        """Stage a courier profile for an existing courier account."""
        raise NotImplementedError

    async def get(
        self, courier_id: int, *, with_details: bool = False, for_update: bool = False
    ) -> CourierProfile | None:
        """Fetch a profile with optional account and zone loading or a profile row lock."""
        raise NotImplementedError

    async def list_page(self, query: CourierQuery) -> RepositoryPage[CourierProfile]:
        """Load and page courier profiles and their accounts and zones."""
        raise NotImplementedError

    async def set_availability(
        self, courier: CourierProfile, *, is_available: bool
    ) -> CourierProfile:
        """Stage the preference for accepting new assignments."""
        raise NotImplementedError

    async def list_zone_ids(self, courier_id: int) -> list[int]:
        """Read the service zone IDs for a courier."""
        raise NotImplementedError

    async def add_zone(self, courier_id: int, zone_id: int) -> CourierZone:
        """Stage membership in a service zone."""
        raise NotImplementedError

    async def remove_zone(self, courier_id: int, zone_id: int) -> None:
        """Delete a courier-zone link while retaining historical assignments."""
        raise NotImplementedError

    async def has_active_assignment(self, courier_id: int) -> bool:
        """Check for an assignment without an end timestamp."""
        raise NotImplementedError

    async def list_available(self, query: AvailableCourierQuery) -> RepositoryPage[CourierProfile]:
        """List eligible candidates using availability, assignment and optional route filters."""
        raise NotImplementedError

    async def is_zone_required_by_active_assignment(self, courier_id: int, zone_id: int) -> bool:
        """Check active pickup and drop-off coverage while the courier profile is locked."""
        raise NotImplementedError
