"""Операции со справочником тарифов."""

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
    """Сервис управления тарифами доставки."""

    session: AsyncSession
    service_levels: ServiceLevelRepository

    async def create_service_level(
        self, actor: Actor, payload: ServiceLevelCreate
    ) -> ServiceLevelRead:
        """Создаёт тариф или сообщает о конфликте кода."""
        ensure_role(actor, UserRole.DISPATCHER)
        async with self.session.begin():
            return ServiceLevelRead.model_validate(await self.service_levels.create(payload))

    async def get_service_level(self, actor: Actor, service_level_id: int) -> ServiceLevelRead:
        """Возвращает видимый текущей роли тариф или вызывает ResourceNotFound."""
        ensure_role(actor, UserRole.CUSTOMER, UserRole.DISPATCHER)
        entry = require_found(await self.service_levels.get(service_level_id))
        if not entry.is_active and actor.role != UserRole.DISPATCHER:
            raise ResourceNotFound("Catalog entry not found")
        return ServiceLevelRead.model_validate(entry)

    async def get_service_levels(
        self, actor: Actor, query: ServiceLevelQuery
    ) -> Page[ServiceLevelRead]:
        """Возвращает страницу тарифов, доступных текущей роли."""
        ensure_role(actor, UserRole.CUSTOMER, UserRole.DISPATCHER)
        if actor.role == UserRole.CUSTOMER:
            query = query.model_copy(update={"is_active": True})
        return project_page(await self.service_levels.list_page(query), ServiceLevelRead, query)

    async def update_service_level(
        self, actor: Actor, service_level_id: int, payload: ServiceLevelUpdate
    ) -> ServiceLevelRead:
        """Обновляет тариф или сообщает о конфликте при изменении уже использованных условий."""
        ensure_role(actor, UserRole.DISPATCHER)
        async with self.session.begin():
            entry = require_found(await self.service_levels.get(service_level_id, lock="update"))
            return ServiceLevelRead.model_validate(
                await self.service_levels.update(entry, payload)
            )
