"""Coordinate analytics."""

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
    """Coordinate analytics."""

    session: AsyncSession
    analytics: AnalyticsRepository
    settings: Settings

    async def get_active_deliveries(
        self, actor: Actor, query: OperationsQuery
    ) -> Page[ActiveDeliveryRow]:
        """List picked-up deliveries with the actual assigned courier and overdue flags."""
        ensure_role(actor, UserRole.DISPATCHER)
        await self._check_zone(query.destination_zone_id)
        return await self.analytics.get_active_deliveries(query)

    async def get_pending_orders(
        self, actor: Actor, query: OperationsQuery
    ) -> Page[PendingOrderRow]:
        """List created orders awaiting assignment with parcel totals."""
        ensure_role(actor, UserRole.DISPATCHER)
        await self._check_zone(query.destination_zone_id)
        return await self.analytics.get_pending_orders(query)

    async def get_courier_performance(
        self, actor: Actor, query: ReportPeriod
    ) -> Page[CourierPerformanceRow]:
        """Count successful and failed terminal outcomes by actual courier."""
        ensure_role(actor, UserRole.DISPATCHER)
        self._check_period(query)
        return await self.analytics.get_courier_performance(
            query, city_timezone=self.settings.city_timezone
        )

    async def get_on_time_delivery_statistics(
        self, actor: Actor, query: ReportPeriod
    ) -> Page[OnTimeDeliveryRow]:
        """Group successful on-time deliveries by destination zone and service level."""
        ensure_role(actor, UserRole.DISPATCHER)
        self._check_period(query)
        return await self.analytics.get_on_time_delivery_statistics(
            query, city_timezone=self.settings.city_timezone
        )

    async def get_average_delivery_time(
        self, actor: Actor, query: ReportPeriod
    ) -> Page[AverageDeliveryTimeRow]:
        """Calculate mean elapsed duration from creation to successful handover."""
        ensure_role(actor, UserRole.DISPATCHER)
        self._check_period(query)
        return await self.analytics.get_average_delivery_time(
            query, city_timezone=self.settings.city_timezone
        )

    async def get_courier_ranking(
        self, actor: Actor, query: CourierRankingQuery
    ) -> Page[CourierRankingRow]:
        """Rank eligible couriers by success rate and on-time handovers over the report period."""
        ensure_role(actor, UserRole.DISPATCHER)
        self._check_period(query)
        return await self.analytics.get_courier_ranking(
            query, city_timezone=self.settings.city_timezone
        )

    async def get_daily_delivery_dynamics(
        self, actor: Actor, query: ReportPeriod
    ) -> Page[DailyDeliveryRow]:
        """Return daily terminal totals and the change relative to the prior day."""
        ensure_role(actor, UserRole.DISPATCHER)
        self._check_period(query)
        return await self.analytics.get_daily_delivery_dynamics(query)

    async def get_zone_workload(
        self, actor: Actor, query: ZoneWorkloadQuery
    ) -> Page[ZoneWorkloadRow]:
        """Count current open workload and overdue orders by destination zone."""
        ensure_role(actor, UserRole.DISPATCHER)
        await self._check_zone(query.destination_zone_id)
        return await self.analytics.get_zone_workload(query)

    async def refresh_materialized_views(self, actor: Actor) -> RefreshResult:
        """Refresh the daily zone materialized view for a dispatcher in its own transaction."""
        ensure_role(actor, UserRole.DISPATCHER)
        async with self.session.begin():
            return await self.analytics.refresh_materialized_views()

    async def get_lifetime_performance(
        self,
        actor: Actor,
        query: PageQuery,
    ) -> Page[CourierPerformanceRow]:
        """Read lifetime courier metrics from the live PostgreSQL view."""
        ensure_role(actor, UserRole.DISPATCHER)
        return await self.analytics.get_lifetime_performance(query)

    async def _check_zone(self, zone_id: int | None) -> None:
        if zone_id is not None:
            require_found(await self.session.get(ServiceZone, zone_id), "Unknown zone")

    def _check_period(self, query: ReportPeriod) -> None:
        days = (query.date_to - query.date_from).days
        if not 1 <= days <= 3660:
            raise BusinessRuleViolation("Choose a report period from 1 to 3660 days")
