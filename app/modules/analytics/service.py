"""Сервис аналитических отчётов."""

from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession

from app.common.enums import UserRole
from app.common.pagination import Page, PageQuery
from app.core.config import Settings
from app.core.exceptions import BusinessRuleViolation, require_found
from app.core.security import Actor, ensure_role
from app.modules.analytics.repository import AnalyticsRepository
from app.modules.analytics.schemas import (
    ActiveDeliveryRow,
    AverageDeliveryTimeRow,
    CourierPerformanceRow,
    CourierRankingQuery,
    CourierRankingRow,
    DailyDeliveryRow,
    OnTimeDeliveryRow,
    OperationsQuery,
    PendingOrderRow,
    RefreshResult,
    ReportPeriod,
    ZoneWorkloadQuery,
    ZoneWorkloadRow,
)
from app.modules.zones.models import ServiceZone


@dataclass(slots=True)
class AnalyticsService:
    """Проверка доступа к отчётам и подготовка параметров запросов."""

    session: AsyncSession
    analytics: AnalyticsRepository
    settings: Settings

    async def get_active_deliveries(
        self, actor: Actor, query: OperationsQuery
    ) -> Page[ActiveDeliveryRow]:
        """Возвращает назначенные доставки и доставки в пути с курьерами и признаком просрочки."""
        ensure_role(actor, UserRole.DISPATCHER)
        await self._check_zone(query.destination_zone_id)
        return await self.analytics.get_active_deliveries(query)

    async def get_pending_orders(
        self, actor: Actor, query: OperationsQuery
    ) -> Page[PendingOrderRow]:
        """Возвращает заказы без назначения с итогами по посылкам."""
        ensure_role(actor, UserRole.DISPATCHER)
        await self._check_zone(query.destination_zone_id)
        return await self.analytics.get_pending_orders(query)

    async def get_courier_performance(
        self, actor: Actor, query: ReportPeriod
    ) -> Page[CourierPerformanceRow]:
        """Подсчитывает успешные и неудачные доставки по фактическим исполнителям."""
        ensure_role(actor, UserRole.DISPATCHER)
        self._check_period(query)
        return await self.analytics.get_courier_performance(
            query, city_timezone=self.settings.city_timezone
        )

    async def get_on_time_delivery_statistics(
        self, actor: Actor, query: ReportPeriod
    ) -> Page[OnTimeDeliveryRow]:
        """Группирует успешные доставки в срок по зонам назначения и тарифам."""
        ensure_role(actor, UserRole.DISPATCHER)
        self._check_period(query)
        return await self.analytics.get_on_time_delivery_statistics(
            query, city_timezone=self.settings.city_timezone
        )

    async def get_average_delivery_time(
        self, actor: Actor, query: ReportPeriod
    ) -> Page[AverageDeliveryTimeRow]:
        """Вычисляет среднее время от создания заказа до вручения."""
        ensure_role(actor, UserRole.DISPATCHER)
        self._check_period(query)
        return await self.analytics.get_average_delivery_time(
            query, city_timezone=self.settings.city_timezone
        )

    async def get_courier_ranking(
        self, actor: Actor, query: CourierRankingQuery
    ) -> Page[CourierRankingRow]:
        """Ранжирует курьеров по успешности и вручениям в срок за период."""
        ensure_role(actor, UserRole.DISPATCHER)
        self._check_period(query)
        return await self.analytics.get_courier_ranking(
            query, city_timezone=self.settings.city_timezone
        )

    async def get_daily_delivery_dynamics(
        self, actor: Actor, query: ReportPeriod
    ) -> Page[DailyDeliveryRow]:
        """Возвращает итоги доставок по дням и изменение к предыдущему дню."""
        ensure_role(actor, UserRole.DISPATCHER)
        self._check_period(query)
        return await self.analytics.get_daily_delivery_dynamics(query)

    async def get_zone_workload(
        self, actor: Actor, query: ZoneWorkloadQuery
    ) -> Page[ZoneWorkloadRow]:
        """Подсчитывает открытые и просроченные заказы по зонам назначения."""
        ensure_role(actor, UserRole.DISPATCHER)
        await self._check_zone(query.destination_zone_id)
        return await self.analytics.get_zone_workload(query)

    async def refresh_materialized_views(self, actor: Actor) -> RefreshResult:
        """Обновляет дневную сводку по запросу диспетчера в отдельной транзакции."""
        ensure_role(actor, UserRole.DISPATCHER)
        async with self.session.begin():
            return await self.analytics.refresh_materialized_views()

    async def get_lifetime_performance(
        self,
        actor: Actor,
        query: PageQuery,
    ) -> Page[CourierPerformanceRow]:
        """Читает показатели курьеров за всё время из представления PostgreSQL."""
        ensure_role(actor, UserRole.DISPATCHER)
        return await self.analytics.get_lifetime_performance(query)

    async def _check_zone(self, zone_id: int | None) -> None:
        if zone_id is not None:
            require_found(await self.session.get(ServiceZone, zone_id), "Unknown zone")

    def _check_period(self, query: ReportPeriod) -> None:
        days = (query.date_to - query.date_from).days
        if not 1 <= days <= 3660:
            raise BusinessRuleViolation("Choose a report period from 1 to 3660 days")
