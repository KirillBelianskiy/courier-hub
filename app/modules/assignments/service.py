"""Назначение, снятие и замена курьера."""

from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession

from app.common.enums import UserRole
from app.common.pagination import Page, project_page
from app.core.exceptions import require_found
from app.core.security import Actor, ensure_role
from app.modules.assignments.repository import AssignmentRepository
from app.modules.assignments.schemas import AssignmentQuery, AssignmentRead
from app.modules.orders.repository import OrderRepository


@dataclass(slots=True)
class AssignmentService:
    """Сервис управления назначениями курьеров."""

    session: AsyncSession
    assignments: AssignmentRepository
    orders: OrderRepository

    async def assign_courier(self, actor: Actor, order_id: int, courier_id: int) -> AssignmentRead:
        """Назначает свободного курьера на заказ через функцию PostgreSQL."""
        ensure_role(actor, UserRole.DISPATCHER)
        async with self.session.begin():
            identifier = await self.assignments.call_assign_courier(
                order_id, courier_id, actor.user_id
            )
            return AssignmentRead.model_validate(
                require_found(await self.assignments.get(identifier))
            )

    async def unassign_courier(
        self, actor: Actor, order_id: int, expected_assignment_id: int
    ) -> AssignmentRead:
        """Закрывает указанное назначение до забора и возвращает заказ в статус CREATED."""
        ensure_role(actor, UserRole.DISPATCHER)
        async with self.session.begin():
            identifier = await self.assignments.call_release(
                order_id, expected_assignment_id, actor.user_id
            )
            return AssignmentRead.model_validate(
                require_found(await self.assignments.get(identifier))
            )

    async def reassign_courier(
        self, actor: Actor, order_id: int, expected_assignment_id: int, courier_id: int
    ) -> AssignmentRead:
        """Заменяет назначение атомарно. При конфликте прежнее назначение сохраняется."""
        ensure_role(actor, UserRole.DISPATCHER)
        async with self.session.begin():
            identifier = await self.assignments.call_release(
                order_id, expected_assignment_id, actor.user_id, courier_id
            )
            return AssignmentRead.model_validate(
                require_found(await self.assignments.get(identifier))
            )

    async def get_active_assignment(self, actor: Actor, order_id: int) -> AssignmentRead:
        """Возвращает активное назначение заказа или вызывает ResourceNotFound."""
        ensure_role(actor, UserRole.DISPATCHER)
        return AssignmentRead.model_validate(
            require_found(await self.assignments.get_active(order_id))
        )

    async def get_assignment_history(
        self, actor: Actor, order_id: int, query: AssignmentQuery
    ) -> Page[AssignmentRead]:
        """Возвращает диспетчеру страницу истории назначений заказа."""
        ensure_role(actor, UserRole.DISPATCHER)
        require_found(await self.orders.get(order_id))
        return project_page(
            await self.assignments.list_for_order(order_id, query), AssignmentRead, query
        )

    async def get_courier_assignments(
        self, actor: Actor, query: AssignmentQuery
    ) -> Page[AssignmentRead]:
        """Возвращает курьеру страницу его назначений с учётом фильтра."""
        ensure_role(actor, UserRole.COURIER)
        return project_page(
            await self.assignments.list_for_courier(actor.user_id, query), AssignmentRead, query
        )
