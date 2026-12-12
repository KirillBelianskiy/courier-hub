"""Управление профилями и доступностью курьеров."""

from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession
from starlette.concurrency import run_in_threadpool

from app.common.enums import UserRole
from app.common.pagination import Page, project_page
from app.core.exceptions import BusinessRuleViolation, require_found
from app.core.security import Actor, ensure_role
from app.modules.auth.service import AuthService
from app.modules.couriers.repository import CourierRepository
from app.modules.couriers.schemas import (
    AvailableCourierQuery,
    CourierCreate,
    CourierQuery,
    CourierRead,
    CourierUpdate,
)
from app.modules.users.repository import UserRepository
from app.modules.users.schemas import UserUpdate
from app.modules.zones.repository import ZoneRepository


@dataclass(slots=True)
class CourierService:
    """Сервис управления курьерами и их зонами."""

    session: AsyncSession
    couriers: CourierRepository
    users: UserRepository
    zones: ZoneRepository
    auth: AuthService

    async def create_courier(self, actor: Actor, payload: CourierCreate) -> CourierRead:
        """Создаёт учётную запись, профиль и связи с зонами в одной транзакции."""
        ensure_role(actor, UserRole.DISPATCHER)
        password_hash = await run_in_threadpool(self.auth.hash_password, payload.password)
        async with self.session.begin():
            zone_ids = sorted(set(payload.zone_ids))
            for zone_id in zone_ids:
                zone = require_found(await self.zones.get(zone_id, for_update=True))
                if not zone.is_active:
                    raise BusinessRuleViolation("The zone is inactive")
            user = await self.users.create(
                email=str(payload.email).lower(),
                full_name=payload.full_name,
                password_hash=password_hash,
                role=UserRole.COURIER,
            )
            await self.couriers.create(user.id)
            for zone_id in zone_ids:
                await self.couriers.add_zone(user.id, zone_id)
            return await self.get_courier(actor, user.id)

    async def get_courier(self, actor: Actor, courier_id: int) -> CourierRead:
        """Возвращает диспетчеру учётную запись, профиль и зоны курьера."""
        ensure_role(actor, UserRole.DISPATCHER)
        return CourierRead.model_validate(
            require_found(await self.couriers.get(courier_id, with_details=True))
        )

    async def get_couriers(self, actor: Actor, query: CourierQuery) -> Page[CourierRead]:
        """Возвращает диспетчеру страницу профилей курьеров."""
        ensure_role(actor, UserRole.DISPATCHER)
        return project_page(await self.couriers.list_page(query), CourierRead, query)

    async def update_courier(
        self, actor: Actor, courier_id: int, payload: CourierUpdate
    ) -> CourierRead:
        """Обновляет имя курьера или вызывает ResourceNotFound."""
        ensure_role(actor, UserRole.DISPATCHER)
        async with self.session.begin():
            require_found(await self.couriers.get(courier_id, for_update=True))
            user = require_found(await self.users.get(courier_id, for_update=True))
            await self.users.update(user, UserUpdate(full_name=payload.full_name))
            return await self.get_courier(actor, courier_id)

    async def set_availability(
        self, actor: Actor, courier_id: int, *, is_available: bool
    ) -> CourierRead:
        """Меняет готовность курьера к новым назначениям, сохраняя текущую работу."""
        ensure_role(actor, UserRole.DISPATCHER)
        async with self.session.begin():
            courier = require_found(await self.couriers.get(courier_id, for_update=True))
            await self.couriers.set_availability(courier, is_available=is_available)
            return await self.get_courier(actor, courier_id)

    async def assign_zone(self, actor: Actor, courier_id: int, zone_id: int) -> CourierRead:
        """Добавляет курьеру активную зону под блокировкой профиля."""
        ensure_role(actor, UserRole.DISPATCHER)
        async with self.session.begin():
            require_found(await self.couriers.get(courier_id, for_update=True))
            zone = require_found(await self.zones.get(zone_id, for_update=True))
            if not zone.is_active:
                raise BusinessRuleViolation("The zone is inactive")
            await self.couriers.add_zone(courier_id, zone_id)
            return await self.get_courier(actor, courier_id)

    async def remove_zone(self, actor: Actor, courier_id: int, zone_id: int) -> None:
        """Удаляет зону курьера, если она не нужна для активного назначения."""
        ensure_role(actor, UserRole.DISPATCHER)
        async with self.session.begin():
            require_found(await self.couriers.get(courier_id, for_update=True))
            require_found(await self.zones.get(zone_id))
            await self.couriers.remove_zone(courier_id, zone_id)

    async def get_available_couriers(
        self, actor: Actor, query: AvailableCourierQuery
    ) -> Page[CourierRead]:
        """Возвращает подходящих курьеров или вызывает ResourceNotFound для неизвестного заказа."""
        ensure_role(actor, UserRole.DISPATCHER)
        return project_page(await self.couriers.list_available(query), CourierRead, query)
