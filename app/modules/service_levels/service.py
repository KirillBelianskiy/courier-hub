"""Coordinate service levels."""

from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession

from app.common.pagination import Page
from app.core.security import Actor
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
        raise NotImplementedError

    async def get_service_level(self, actor: Actor, service_level_id: int) -> ServiceLevelRead:
        """Read an offer visible by role or raise ResourceNotFound."""
        raise NotImplementedError

    async def get_service_levels(
        self, actor: Actor, query: ServiceLevelQuery
    ) -> Page[ServiceLevelRead]:
        """Page through available offers according to the actor's role."""
        raise NotImplementedError

    async def update_service_level(
        self, actor: Actor, service_level_id: int, payload: ServiceLevelUpdate
    ) -> ServiceLevelRead:
        """Update an offer or report a conflict when historical terms would change."""
        raise NotImplementedError
