"""Запросы и операции над назначениями."""

from dataclasses import dataclass

from sqlalchemy import Select, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.pagination import RepositoryPage
from app.db.queries import paginate
from app.modules.assignments.models import CourierAssignment
from app.modules.assignments.schemas import AssignmentQuery


@dataclass(slots=True)
class AssignmentRepository:
    """Репозиторий назначений курьеров."""

    session: AsyncSession

    async def get(self, assignment_id: int) -> CourierAssignment | None:
        """Находит назначение по идентификатору после изменения состояния."""
        return await self.session.get(CourierAssignment, assignment_id)

    async def get_active(self, order_id: int) -> CourierAssignment | None:
        """Находит единственное открытое назначение заказа."""
        return (
            await self.session.scalars(
                select(CourierAssignment).where(
                    CourierAssignment.order_id == order_id, CourierAssignment.ended_at.is_(None)
                )
            )
        ).one_or_none()

    async def list_for_order(
        self, order_id: int, query: AssignmentQuery
    ) -> RepositoryPage[CourierAssignment]:
        """Возвращает отсортированную страницу истории назначений заказа."""
        stmt = select(CourierAssignment).where(CourierAssignment.order_id == order_id)
        return await self._list(stmt, query)

    async def list_for_courier(
        self, courier_id: int, query: AssignmentQuery
    ) -> RepositoryPage[CourierAssignment]:
        """Возвращает отсортированную страницу назначений курьера."""
        stmt = select(CourierAssignment).where(CourierAssignment.courier_id == courier_id)
        return await self._list(stmt, query)

    async def call_assign_courier(self, order_id: int, courier_id: int, dispatcher_id: int) -> int:
        """Вызывает функцию назначения курьера в текущей транзакции."""
        result = await self.session.execute(
            text("SELECT courier.assign_courier(:order_id, :courier_id, :dispatcher_id)"),
            {"order_id": order_id, "courier_id": courier_id, "dispatcher_id": dispatcher_id},
        )
        return int(result.scalar_one())

    async def call_release(
        self,
        order_id: int,
        expected_assignment_id: int,
        dispatcher_id: int,
        replacement_id: int | None = None,
    ) -> int:
        """Закрывает указанное назначение и при необходимости заменяет его в одной транзакции."""
        result = await self.session.execute(
            text("SELECT courier.release_assignment(:order_id, :assignment_id, :actor, :new_id)"),
            {
                "order_id": order_id,
                "assignment_id": expected_assignment_id,
                "actor": dispatcher_id,
                "new_id": replacement_id,
            },
        )
        return int(result.scalar_one())

    async def call_confirm_pickup(self, order_id: int, courier_id: int) -> int:
        """Проверяет исполнителя и фиксирует забор по текущему назначению."""
        result = await self.session.execute(
            text("SELECT courier.confirm_pickup(:order_id, :courier_id)"),
            {"order_id": order_id, "courier_id": courier_id},
        )
        return int(result.scalar_one())

    async def _list(
        self, stmt: Select[tuple[CourierAssignment]], query: AssignmentQuery
    ) -> RepositoryPage[CourierAssignment]:
        if query.active_only:
            stmt = stmt.where(CourierAssignment.ended_at.is_(None))
        sort = {"id": CourierAssignment.id, "assigned_at": CourierAssignment.assigned_at}
        return await paginate(self.session, stmt, query, sort[query.sort], CourierAssignment.id)
