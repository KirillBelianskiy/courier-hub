"""Coordinate service levels."""

from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession

from app.common.enums import UserRole
from app.common.pagination import Page, project_page
from app.core.exceptions import ResourceNotFound, require_found
from app.core.security import Actor, ensure_role
from app.modules.service_levels.repository import ServiceLevelRepository
from app.modules.service_levels.schemas import (
    ServiceLevelCreate,
    ServiceLevelQuery,
    ServiceLevelRead,
    ServiceLevelUpdate,
)


@dataclass(slots=True)
class ServiceLevelService:
    """Coordinate service levels."""

    session: AsyncSession
    service_levels: ServiceLevelRepository

    async def create_service_level(
        self, actor: Actor, payload: ServiceLevelCreate
    ) -> ServiceLevelRead:
        """Create a delivery offer or report duplicate code."""
        ensure_role(actor, UserRole.DISPATCHER)
        async with self.session.begin():
            return ServiceLevelRead.model_validate(await self.service_levels.create(payload))

    async def get_service_level(self, actor: Actor, service_level_id: int) -> ServiceLevelRead:
        """Read an offer visible by role or raise ResourceNotFound."""
        ensure_role(actor, UserRole.CUSTOMER, UserRole.DISPATCHER)
        entry = require_found(await self.service_levels.get(service_level_id))
        if not entry.is_active and actor.role != UserRole.DISPATCHER:
            raise ResourceNotFound("Catalog entry not found")
        return ServiceLevelRead.model_validate(entry)

    async def get_service_levels(
        self, actor: Actor, query: ServiceLevelQuery
    ) -> Page[ServiceLevelRead]:
        """Page through available offers according to the actor's role."""
        ensure_role(actor, UserRole.CUSTOMER, UserRole.DISPATCHER)
        if actor.role == UserRole.CUSTOMER:
            query = query.model_copy(update={"is_active": True})
        return project_page(await self.service_levels.list_page(query), ServiceLevelRead, query)

    async def update_service_level(
        self, actor: Actor, service_level_id: int, payload: ServiceLevelUpdate
    ) -> ServiceLevelRead:
        """Update an offer or report a conflict when historical terms would change."""
        ensure_role(actor, UserRole.DISPATCHER)
        async with self.session.begin():
            entry = require_found(await self.service_levels.get(service_level_id, for_update=True))
            return ServiceLevelRead.model_validate(
                await self.service_levels.update(entry, payload)
            )
