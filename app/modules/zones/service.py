"""Coordinate zones."""

from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession

from app.common.pagination import Page
from app.core.security import Actor
from app.modules.zones.repository import ZoneRepository
from app.modules.zones.schemas import ZoneCreate, ZoneQuery, ZoneRead, ZoneUpdate


@dataclass(slots=True)
class ZoneService:
    """Coordinate zones."""

    session: AsyncSession
    zones: ZoneRepository

    async def create_zone(self, actor: Actor, payload: ZoneCreate) -> ZoneRead:
        """Create a zone or raise StateConflict for a duplicate code."""
        raise NotImplementedError

    async def get_zone(self, actor: Actor, zone_id: int) -> ZoneRead:
        """Read a zone visible by role or raise ResourceNotFound."""
        raise NotImplementedError

    async def get_zones(self, actor: Actor, query: ZoneQuery) -> Page[ZoneRead]:
        """Page through visible zones and enforce customer catalog visibility."""
        raise NotImplementedError

    async def update_zone(self, actor: Actor, zone_id: int, payload: ZoneUpdate) -> ZoneRead:
        """Change catalog attributes while keeping the stable zone identity."""
        raise NotImplementedError
