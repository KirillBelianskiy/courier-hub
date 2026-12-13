"""Операции адресной книги."""

from dataclasses import dataclass
from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.common.enums import UserRole
from app.common.pagination import Page, project_page
from app.core.exceptions import BusinessRuleViolation, StateConflict, require_found
from app.core.security import Actor, ensure_role
from app.modules.addresses.repository import AddressRepository
from app.modules.addresses.schemas import AddressCreate, AddressQuery, AddressRead, AddressUpdate
from app.modules.zones.repository import ZoneRepository


@dataclass(slots=True)
class AddressService:
    """Сервис управления адресной книгой клиента."""

    session: AsyncSession
    addresses: AddressRepository
    zones: ZoneRepository

    async def create_address(self, actor: Actor, payload: AddressCreate) -> AddressRead:
        """Создаёт адрес клиента в активной зоне или вызывает BusinessRuleViolation."""
        ensure_role(actor, UserRole.CUSTOMER)
        async with self.session.begin():
            zone = require_found(await self.zones.get(payload.zone_id, for_update=True))
            if not zone.is_active:
                raise BusinessRuleViolation("The zone is inactive")
            return AddressRead.model_validate(await self.addresses.create(actor.user_id, payload))

    async def get_address(self, actor: Actor, address_id: int) -> AddressRead:
        """Находит версию адреса клиента или вызывает ResourceNotFound."""
        ensure_role(actor, UserRole.CUSTOMER)
        return AddressRead.model_validate(
            require_found(await self.addresses.get(actor.user_id, address_id))
        )

    async def get_addresses(self, actor: Actor, query: AddressQuery) -> Page[AddressRead]:
        """Возвращает страницу адресной книги клиента."""
        ensure_role(actor, UserRole.CUSTOMER)
        return project_page(
            await self.addresses.list_page(actor.user_id, query), AddressRead, query
        )

    async def update_address(
        self, actor: Actor, address_id: int, payload: AddressUpdate
    ) -> AddressRead:
        """Архивирует текущую версию и создаёт замену в одной транзакции."""
        ensure_role(actor, UserRole.CUSTOMER)
        async with self.session.begin():
            old = require_found(
                await self.addresses.get(actor.user_id, address_id, for_update=True)
            )
            if old.archived_at is not None:
                raise StateConflict("Address revision has already been archived")
            zone = require_found(await self.zones.get(payload.zone_id, for_update=True))
            if not zone.is_active:
                raise BusinessRuleViolation("The zone is inactive")
            await self.addresses.archive(old, archived_at=datetime.now(UTC))
            return AddressRead.model_validate(await self.addresses.create(actor.user_id, payload))

    async def delete_address(self, actor: Actor, address_id: int) -> None:
        """Архивирует адрес клиента с сохранением ссылок из заказов."""
        ensure_role(actor, UserRole.CUSTOMER)
        async with self.session.begin():
            address = require_found(
                await self.addresses.get(actor.user_id, address_id, for_update=True)
            )
            if address.archived_at is None:
                await self.addresses.archive(address, archived_at=datetime.now(UTC))
