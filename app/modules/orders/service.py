"""Операции жизненного цикла заказа."""

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from sqlalchemy.ext.asyncio import AsyncSession

from app.common.enums import OrderStatus, UserRole
from app.common.pagination import Page, PageQuery, project_page
from app.core.exceptions import (
    BusinessRuleViolation,
    StateConflict,
    require_found,
)
from app.core.security import Actor, ensure_role
from app.modules.deliveries.repository import DeliveryRepository
from app.modules.deliveries.schemas import DeliveryAttemptRead
from app.modules.orders.repository import OrderRepository
from app.modules.orders.schemas import (
    OrderCreate,
    OrderQuery,
    OrderRead,
    OrderStatusRead,
    OrderSummary,
    OrderUpdate,
)
from app.modules.service_levels.models import ServiceLevel
from app.modules.service_levels.repository import ServiceLevelRepository


@dataclass(slots=True)
class OrderService:
    """Сервис оформления, редактирования и отмены заказов."""

    session: AsyncSession
    orders: OrderRepository
    service_levels: ServiceLevelRepository
    deliveries: DeliveryRepository

    async def create_order(self, actor: Actor, payload: OrderCreate) -> OrderRead:
        """Создаёт заказ и все посылки в одной транзакции с откатом при ошибке проверки."""
        ensure_role(actor, UserRole.CUSTOMER)
        async with self.session.begin():
            await self.orders.lock_route(
                actor.user_id, payload.pickup_address_id, payload.dropoff_address_id
            )
            level = await self._active_level(payload.service_level_id)
            await self.orders.set_actor_context(actor.user_id)
            now = datetime.now(UTC)
            order = await self.orders.create(
                pickup_address_id=payload.pickup_address_id,
                dropoff_address_id=payload.dropoff_address_id,
                service_level_id=level.id,
                created_at=now,
                due_at=now + timedelta(minutes=level.sla_minutes),
                recipient_name=payload.recipient_name,
                recipient_phone=payload.recipient_phone,
            )
            await self.orders.replace_parcels(order.id, payload.parcels)
            return await self.get_order(actor, order.id)

    async def get_order(self, actor: Actor, order_id: int) -> OrderRead:
        """Возвращает доступный пользователю заказ или вызывает ResourceNotFound."""
        return OrderRead.model_validate(
            require_found(await self.orders.get_visible(order_id, actor))
        )

    async def get_orders(self, actor: Actor, query: OrderQuery) -> Page[OrderSummary]:
        """Возвращает страницу заказов, доступных пользователю по его роли."""
        return project_page(await self.orders.list_page(actor, query), OrderSummary, query)

    async def update_order(self, actor: Actor, order_id: int, payload: OrderUpdate) -> OrderRead:
        """Заменяет посылки и тариф до первого назначения или вызывает StateConflict."""
        ensure_role(actor, UserRole.CUSTOMER)
        async with self.session.begin():
            order = require_found(await self.orders.lock_owned(order_id, actor.user_id))
            if order.status != OrderStatus.CREATED or await self.orders.has_assignments(order_id):
                raise StateConflict("Order composition is frozen")
            level = await self._active_level(payload.service_level_id)
            await self.orders.set_actor_context(actor.user_id)
            order.service_level_id = level.id
            order.due_at = order.created_at + timedelta(minutes=level.sla_minutes)
            await self.orders.replace_parcels(order_id, payload.parcels)
            return await self.get_order(actor, order_id)

    async def cancel_order(self, actor: Actor, order_id: int) -> OrderSummary:
        """Отменяет заказ клиента до забора и закрывает активное назначение в одной транзакции."""
        ensure_role(actor, UserRole.CUSTOMER)
        async with self.session.begin():
            await self.orders.call_cancel_order(order_id, actor.user_id)
            return OrderSummary.model_validate(
                require_found(await self.orders.get_visible(order_id, actor))
            )

    async def get_order_history(
        self, actor: Actor, order_id: int, query: PageQuery
    ) -> Page[OrderStatusRead]:
        """Проверяет доступ к заказу и возвращает историю его статусов."""
        require_found(await self.orders.get_visible(order_id, actor))
        return project_page(
            await self.orders.get_status_history(order_id, query), OrderStatusRead, query
        )

    async def _active_level(self, level_id: int) -> ServiceLevel:
        level = require_found(await self.service_levels.get(level_id, lock="share"))
        if not level.is_active:
            raise BusinessRuleViolation("The service level is inactive")
        return level

    async def get_order_result(self, actor: Actor, order_id: int) -> DeliveryAttemptRead:
        """Возвращает итог доставки доступного пользователю заказа."""
        require_found(await self.orders.get_visible(order_id, actor))
        return DeliveryAttemptRead.model_validate(
            require_found(await self.deliveries.get_for_order(order_id), "No terminal outcome")
        )
