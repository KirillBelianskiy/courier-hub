"""Coordinate addresses."""

from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession

from app.common.pagination import Page
from app.core.security import Actor
from app.modules.addresses.repository import AddressRepository
from app.modules.addresses.schemas import AddressCreate, AddressQuery, AddressRead, AddressUpdate
from app.modules.zones.repository import ZoneRepository


@dataclass(slots=True)
class AddressService:
    """Coordinate addresses."""

    session: AsyncSession
    addresses: AddressRepository
    zones: ZoneRepository

    async def create_address(self, actor: Actor, payload: AddressCreate) -> AddressRead:
        """Create an owned address in an active zone or raise BusinessRuleViolation."""
        raise NotImplementedError

    async def get_address(self, actor: Actor, address_id: int) -> AddressRead:
        """Find an owned revision or raise ResourceNotFound."""
        raise NotImplementedError

    async def get_addresses(self, actor: Actor, query: AddressQuery) -> Page[AddressRead]:
        """Page through the customer's address book."""
        raise NotImplementedError

    async def update_address(
        self, actor: Actor, address_id: int, payload: AddressUpdate
    ) -> AddressRead:
        """Archive the active revision and create its replacement atomically."""
        raise NotImplementedError

    async def delete_address(self, actor: Actor, address_id: int) -> None:
        """Archive the owned address while preserving existing order references."""
        raise NotImplementedError
