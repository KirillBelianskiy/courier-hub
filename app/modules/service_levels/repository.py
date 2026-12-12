"""Persist and read service levels."""

from dataclasses import dataclass
from typing import Literal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.pagination import RepositoryPage
from app.db.queries import paginate
from app.modules.service_levels.models import ServiceLevel
from app.modules.service_levels.schemas import (
    ServiceLevelCreate,
    ServiceLevelQuery,
    ServiceLevelUpdate,
)


@dataclass(slots=True)
class ServiceLevelRepository:
    """Persist and read service levels."""

    session: AsyncSession

    async def create(self, payload: ServiceLevelCreate) -> ServiceLevel:
        """Stage a new service level with a unique code."""
        entry = ServiceLevel(**payload.model_dump())
        self.session.add(entry)
        await self.session.flush()
        return entry

    async def get(
        self, service_level_id: int, *, lock: Literal["share", "update"] | None = None
    ) -> ServiceLevel | None:
        """Share terms between orders and take an exclusive lock only for catalog changes."""
        return await self.session.get(
            ServiceLevel,
            service_level_id,
            with_for_update={"read": lock == "share"} if lock else None,
        )

    async def list_page(self, query: ServiceLevelQuery) -> RepositoryPage[ServiceLevel]:
        """Page through the catalog using active-state filtering and stable ordering."""
        stmt = select(ServiceLevel)
        if query.is_active is not None:
            stmt = stmt.where(ServiceLevel.is_active == query.is_active)
        sort = {
            "id": ServiceLevel.id,
            "code": ServiceLevel.code,
            "name": ServiceLevel.name,
            "sla_minutes": ServiceLevel.sla_minutes,
        }
        return await paginate(self.session, stmt, query, sort[query.sort], ServiceLevel.id)

    async def update(self, level: ServiceLevel, payload: ServiceLevelUpdate) -> ServiceLevel:
        """Stage permitted changes to the offer."""
        level.name = payload.name
        level.is_active = payload.is_active
        level.sla_minutes = payload.sla_minutes
        level.max_weight_kg = payload.max_weight_kg
        return level
