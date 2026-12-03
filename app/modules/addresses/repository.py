"""Persist and read addresses."""

from dataclasses import dataclass
from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.common.pagination import RepositoryPage
from app.modules.addresses.models import Address
from app.modules.addresses.schemas import AddressCreate, AddressQuery, AddressUpdate


@dataclass(slots=True)
class AddressRepository:
    """Persist and read addresses."""

    session: AsyncSession

    async def create(self, customer_id: int, payload: AddressCreate | AddressUpdate) -> Address:
        """Stage a new immutable address revision for the owner."""
        raise NotImplementedError

    async def get(
        self, customer_id: int, address_id: int, *, for_update: bool = False
    ) -> Address | None:
        """Fetch an owned address even when archived and optionally lock the row."""
        raise NotImplementedError

    async def list_page(self, customer_id: int, query: AddressQuery) -> RepositoryPage[Address]:
        """Page through revisions belonging to the specified customer."""
        raise NotImplementedError

    async def archive(self, address: Address, *, archived_at: datetime) -> None:
        """Set the archive timestamp while preserving historical geographic fields."""
        raise NotImplementedError
