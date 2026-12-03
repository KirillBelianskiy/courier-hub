"""Persist and read deliveries."""

from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession

from app.common.enums import DeliveryOutcome
from app.common.pagination import RepositoryPage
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
        raise NotImplementedError

    async def get(self, attempt_id: int) -> DeliveryAttempt | None:
        """Fetch the attempt created by the completion function."""
        raise NotImplementedError

    async def get_for_order(self, order_id: int) -> DeliveryAttempt | None:
        """Fetch the single final attempt of an order."""
        raise NotImplementedError

    async def list_for_courier(
        self, courier_id: int, query: DeliveryHistoryQuery
    ) -> RepositoryPage[DeliveryAttempt]:
        """Page through terminal outcomes linked to the courier's actual assignments."""
        raise NotImplementedError
