"""Операции со справочником зон."""

from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession

from app.common.enums import UserRole
from app.common.pagination import Page, project_page
from app.core.exceptions import ResourceNotFound, require_found
from app.core.security import Actor, ensure_role
from app.modules.zones.repository import ZoneRepository
from app.modules.zones.schemas import ZoneCreate, ZoneQuery, ZoneRead, ZoneUpdate


@dataclass(slots=True)
class ZoneService:
    """Сервис управления зонами обслуживания."""

    session: AsyncSession
    zones: ZoneRepository

    async def create_zone(self, actor: Actor, payload: ZoneCreate) -> ZoneRead:
        """Создаёт зону или вызывает StateConflict при повторе кода."""
        ensure_role(actor, UserRole.DISPATCHER)
        async with self.session.begin():
            return ZoneRead.model_validate(await self.zones.create(payload))

    async def get_zone(self, actor: Actor, zone_id: int) -> ZoneRead:
        """Возвращает видимую текущей роли зону или вызывает ResourceNotFound."""
        ensure_role(actor, UserRole.CUSTOMER, UserRole.DISPATCHER)
        entry = require_found(await self.zones.get(zone_id))
        if not entry.is_active and actor.role != UserRole.DISPATCHER:
            raise ResourceNotFound("Catalog entry not found")
        return ZoneRead.model_validate(entry)

    async def get_zones(self, actor: Actor, query: ZoneQuery) -> Page[ZoneRead]:
        """Возвращает страницу зон с учётом доступности для роли пользователя."""
        ensure_role(actor, UserRole.CUSTOMER, UserRole.DISPATCHER)
        if actor.role == UserRole.CUSTOMER:
            query = query.model_copy(update={"is_active": True})
        return project_page(await self.zones.list_page(query), ZoneRead, query)

    async def update_zone(self, actor: Actor, zone_id: int, payload: ZoneUpdate) -> ZoneRead:
        """Меняет атрибуты зоны с сохранением её идентификатора."""
        ensure_role(actor, UserRole.DISPATCHER)
        async with self.session.begin():
            entry = require_found(await self.zones.get(zone_id, for_update=True))
            return ZoneRead.model_validate(await self.zones.update(entry, payload))
