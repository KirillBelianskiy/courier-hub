"""Persist and read zones."""

from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.pagination import RepositoryPage
from app.db.queries import paginate
from app.modules.zones.models import ServiceZone
from app.modules.zones.schemas import ZoneCreate, ZoneQuery, ZoneUpdate


@dataclass(slots=True)
class ZoneRepository:
    """Persist and read zones."""

    session: AsyncSession

    async def create(self, payload: ZoneCreate) -> ServiceZone:
        """Stage a new zone with a unique code."""
        entry = ServiceZone(**payload.model_dump())
        self.session.add(entry)
        await self.session.flush()
        return entry

    async def get(self, zone_id: int, *, for_update: bool = False) -> ServiceZone | None:
        """Read a zone and optionally lock it for catalog changes."""
        return await self.session.get(ServiceZone, zone_id, with_for_update=for_update)

    async def list_page(self, query: ZoneQuery) -> RepositoryPage[ServiceZone]:
        """Apply the activation filter, sort and pagination."""
        stmt = select(ServiceZone)
        if query.is_active is not None:
            stmt = stmt.where(ServiceZone.is_active == query.is_active)
        sort = {"id": ServiceZone.id, "code": ServiceZone.code, "name": ServiceZone.name}
        return await paginate(self.session, stmt, query, sort[query.sort], ServiceZone.id)

    async def update(self, zone: ServiceZone, payload: ZoneUpdate) -> ServiceZone:
        """Stage a change to display name or activation."""
        zone.name = payload.name
        zone.is_active = payload.is_active
        return zone
