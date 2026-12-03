"""Persist and read analytics."""

from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession

from app.common.pagination import Page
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


@dataclass(slots=True)
class AnalyticsRepository:
    """Persist and read analytics."""

    session: AsyncSession

    async def get_active_deliveries(self, query: OperationsQuery) -> Page[ActiveDeliveryRow]:
        """List picked-up deliveries with the actual assigned courier and overdue flags."""
        raise NotImplementedError

    async def get_pending_orders(self, query: OperationsQuery) -> Page[PendingOrderRow]:
        """List created orders awaiting assignment with parcel totals."""
        raise NotImplementedError

    async def get_courier_performance(
        self, query: ReportPeriod, *, city_timezone: str
    ) -> Page[CourierPerformanceRow]:
        """Count successful and failed terminal outcomes by actual courier."""
        raise NotImplementedError

    async def get_on_time_delivery_statistics(
        self, query: ReportPeriod, *, city_timezone: str
    ) -> Page[OnTimeDeliveryRow]:
        """Group successful on-time deliveries by destination zone and service level."""
        raise NotImplementedError

    async def get_average_delivery_time(
        self, query: ReportPeriod, *, city_timezone: str
    ) -> Page[AverageDeliveryTimeRow]:
        """Calculate mean elapsed duration from creation to successful handover."""
        raise NotImplementedError

    async def get_courier_ranking(
        self, query: CourierRankingQuery, *, city_timezone: str
    ) -> Page[CourierRankingRow]:
        """Rank eligible couriers by success rate and on-time handovers over the report period."""
        raise NotImplementedError

    async def get_daily_delivery_dynamics(self, query: ReportPeriod) -> Page[DailyDeliveryRow]:
        """Return daily terminal totals and the change relative to the prior day."""
        raise NotImplementedError

    async def get_zone_workload(self, query: ZoneWorkloadQuery) -> Page[ZoneWorkloadRow]:
        """Count current open workload and overdue orders by destination zone."""
        raise NotImplementedError

    async def refresh_materialized_views(self) -> RefreshResult:
        """Refresh the daily zone materialized view through its restricted database wrapper."""
        raise NotImplementedError
