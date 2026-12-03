"""Persist and read zones."""

from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession

from app.common.pagination import RepositoryPage
from app.modules.zones.models import ServiceZone
from app.modules.zones.schemas import ZoneCreate, ZoneQuery, ZoneUpdate


@dataclass(slots=True)
class ZoneRepository:
    """Persist and read zones."""

    session: AsyncSession

    async def create(self, payload: ZoneCreate) -> ServiceZone:
        """Stage a new zone with a unique code."""
        raise NotImplementedError

    async def get(self, zone_id: int, *, for_update: bool = False) -> ServiceZone | None:
        """Read a zone and optionally lock it for catalog changes."""
        raise NotImplementedError

    async def list_page(self, query: ZoneQuery) -> RepositoryPage[ServiceZone]:
        """Apply the activation filter, sort and pagination."""
        raise NotImplementedError

    async def update(self, zone: ServiceZone, payload: ZoneUpdate) -> ServiceZone:
        """Stage a change to display name or activation."""
        raise NotImplementedError
