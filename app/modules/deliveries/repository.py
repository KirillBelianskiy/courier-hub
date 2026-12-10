"""Persist and read deliveries."""

from dataclasses import dataclass

from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.enums import DeliveryOutcome
from app.common.pagination import RepositoryPage
from app.db.queries import paginate
from app.modules.assignments.models import CourierAssignment
from app.modules.deliveries.models import DeliveryAttempt
from app.modules.deliveries.schemas import DeliveryHistoryQuery


@dataclass(slots=True)
class DeliveryRepository:
    """Persist and read deliveries."""

    session: AsyncSession

    async def call_complete_delivery(
        self, order_id: int, courier_id: int, outcome: DeliveryOutcome, failure_reason: str | None
    ) -> int:
        """Invoke terminal completion in PostgreSQL and return the attempt identity."""
        result = await self.session.execute(
            text(
                "SELECT courier.complete_delivery("
                ":o, :c, CAST(:outcome AS courier.delivery_outcome), :reason)"
            ),
            {"o": order_id, "c": courier_id, "outcome": outcome.value, "reason": failure_reason},
        )
        return int(result.scalar_one())

    async def get(self, attempt_id: int) -> DeliveryAttempt | None:
        """Fetch the attempt created by the completion function."""
        return await self.session.get(DeliveryAttempt, attempt_id)

    async def get_for_order(self, order_id: int) -> DeliveryAttempt | None:
        """Fetch the single final attempt of an order."""
        return (
            await self.session.scalars(
                select(DeliveryAttempt).where(DeliveryAttempt.order_id == order_id)
            )
        ).one_or_none()

    async def list_for_courier(
        self, courier_id: int, query: DeliveryHistoryQuery
    ) -> RepositoryPage[DeliveryAttempt]:
        """Page through terminal outcomes linked to the courier's actual assignments."""
        stmt = (
            select(DeliveryAttempt)
            .join(CourierAssignment, CourierAssignment.id == DeliveryAttempt.assignment_id)
            .where(CourierAssignment.courier_id == courier_id)
        )
        if query.outcome is not None:
            stmt = stmt.where(DeliveryAttempt.outcome == query.outcome)
        sort = {"id": DeliveryAttempt.id, "finished_at": DeliveryAttempt.finished_at}
        return await paginate(self.session, stmt, query, sort[query.sort], DeliveryAttempt.id)
