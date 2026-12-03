"""Persist and read service levels."""

from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession

from app.common.pagination import RepositoryPage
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
        raise NotImplementedError

    async def get(self, service_level_id: int, *, for_update: bool = False) -> ServiceLevel | None:
        """Read a service level and optionally lock its terms for validation or update."""
        raise NotImplementedError

    async def list_page(self, query: ServiceLevelQuery) -> RepositoryPage[ServiceLevel]:
        """Page through the catalog using active-state filtering and stable ordering."""
        raise NotImplementedError

    async def update(self, level: ServiceLevel, payload: ServiceLevelUpdate) -> ServiceLevel:
        """Stage permitted changes to the offer."""
        raise NotImplementedError

    async def has_orders(self, service_level_id: int) -> bool:
        """Find orders referencing the level while its catalog row remains locked."""
        raise NotImplementedError
