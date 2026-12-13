"""Запросы к адресной книге."""

from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.pagination import RepositoryPage
from app.db.queries import paginate
from app.modules.addresses.models import Address
from app.modules.addresses.schemas import AddressCreate, AddressQuery, AddressUpdate


@dataclass(slots=True)
class AddressRepository:
    """Репозиторий версий адресов."""

    session: AsyncSession

    async def create(self, customer_id: int, payload: AddressCreate | AddressUpdate) -> Address:
        """Добавляет новую неизменяемую версию адреса клиента."""
        address = Address(customer_id=customer_id, **payload.model_dump())
        self.session.add(address)
        await self.session.flush()
        return address

    async def get(
        self, customer_id: int, address_id: int, *, for_update: bool = False
    ) -> Address | None:
        """Находит версию адреса, включая архивные, и при необходимости блокирует строку."""
        stmt = select(Address).where(Address.id == address_id, Address.customer_id == customer_id)
        return (
            await self.session.scalars(stmt.with_for_update() if for_update else stmt)
        ).one_or_none()

    async def list_page(self, customer_id: int, query: AddressQuery) -> RepositoryPage[Address]:
        """Возвращает страницу версий адресов указанного клиента."""
        stmt = select(Address).where(Address.customer_id == customer_id)
        if not query.include_archived:
            stmt = stmt.where(Address.archived_at.is_(None))
        if query.zone_id is not None:
            stmt = stmt.where(Address.zone_id == query.zone_id)
        sort = {"id": Address.id, "created_at": Address.created_at, "street": Address.street}
        return await paginate(self.session, stmt, query, sort[query.sort], Address.id)

    async def archive(self, address: Address, *, archived_at: datetime) -> None:
        """Устанавливает дату архивации, сохраняя исторические реквизиты адреса."""
        address.archived_at = archived_at
