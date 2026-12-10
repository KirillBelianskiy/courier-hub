"""Persist and read analytics."""

from dataclasses import dataclass
from datetime import UTC, datetime, time
from functools import lru_cache
from pathlib import Path
from zoneinfo import ZoneInfo

from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.enums import SortDirection
from app.common.pagination import Page, PageQuery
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
        return await self._page(
            "active_deliveries",
            ActiveDeliveryRow,
            query,
            self._operations(query),
            {"id": "id", "created_at": "created_at", "due_at": "due_at"}[query.sort],
            "id",
        )

    async def get_pending_orders(self, query: OperationsQuery) -> Page[PendingOrderRow]:
        """List created orders awaiting assignment with parcel totals."""
        return await self._page(
            "pending_orders",
            PendingOrderRow,
            query,
            self._operations(query),
            {"id": "id", "created_at": "created_at", "due_at": "due_at"}[query.sort],
            "id",
        )

    async def get_courier_performance(
        self, query: ReportPeriod, *, city_timezone: str
    ) -> Page[CourierPerformanceRow]:
        """Count successful and failed terminal outcomes by actual courier."""
        return await self._page(
            "courier_performance",
            CourierPerformanceRow,
            query,
            self._period(query, city_timezone),
            "courier_id",
        )

    async def get_on_time_delivery_statistics(
        self, query: ReportPeriod, *, city_timezone: str
    ) -> Page[OnTimeDeliveryRow]:
        """Group successful on-time deliveries by destination zone and service level."""
        return await self._page(
            "on_time_delivery_statistics",
            OnTimeDeliveryRow,
            query,
            self._period(query, city_timezone),
            "destination_zone_id",
            "service_level_id",
        )

    async def get_average_delivery_time(
        self, query: ReportPeriod, *, city_timezone: str
    ) -> Page[AverageDeliveryTimeRow]:
        """Calculate mean elapsed duration from creation to successful handover."""
        return await self._page(
            "average_delivery_time",
            AverageDeliveryTimeRow,
            query,
            self._period(query, city_timezone),
            "service_level_id",
        )

    async def get_courier_ranking(
        self, query: CourierRankingQuery, *, city_timezone: str
    ) -> Page[CourierRankingRow]:
        """Rank eligible couriers by success rate and on-time handovers over the report period."""
        return await self._page(
            "courier_ranking",
            CourierRankingRow,
            query,
            self._period(query, city_timezone) | {"min_attempts": query.min_attempts},
            "rank",
            "courier_id",
        )

    async def get_daily_delivery_dynamics(self, query: ReportPeriod) -> Page[DailyDeliveryRow]:
        """Return daily terminal totals and the change relative to the prior day."""
        return await self._page(
            "daily_delivery_dynamics",
            DailyDeliveryRow,
            query,
            {"date_from": query.date_from, "date_to": query.date_to},
            "day",
        )

    async def get_zone_workload(self, query: ZoneWorkloadQuery) -> Page[ZoneWorkloadRow]:
        """Count current open workload and overdue orders by destination zone."""
        return await self._page(
            "zone_workload",
            ZoneWorkloadRow,
            query,
            self._operations(query),
            {
                "zone_id": "zone_id",
                "open_orders": "open_orders",
                "overdue_orders": "overdue_orders",
            }[query.sort],
            "zone_id",
        )

    async def refresh_materialized_views(self) -> RefreshResult:
        """Refresh the daily zone materialized view through its restricted database wrapper."""
        result = await self.session.execute(text("SELECT courier.refresh_zone_daily_statistics()"))
        return RefreshResult(
            view_name="mv_zone_daily_statistics", refreshed_at=result.scalar_one()
        )

    async def get_lifetime_performance(self, query: PageQuery) -> Page[CourierPerformanceRow]:
        """Read the view's lifetime courier counts with the success percentage."""
        return await self._page("courier_lifetime", CourierPerformanceRow, query, {}, "courier_id")

    async def _page[T: BaseModel](
        self,
        name: str,
        model: type[T],
        query: PageQuery,
        parameters: dict[str, object],
        *columns: str,
    ) -> Page[T]:
        source = report_sql(name)
        direction = "DESC" if query.direction == SortDirection.DESC else "ASC"
        order_by = ", ".join(f"{column} {direction}" for column in dict.fromkeys(columns))
        total = await self.session.scalar(
            text(f"SELECT count(*) FROM ({source}) AS report"), parameters
        )
        rows = (
            await self.session.execute(
                text(
                    f"SELECT * FROM ({source}) AS report ORDER BY {order_by} "
                    "LIMIT :limit OFFSET :offset"
                ),
                parameters | {"limit": query.limit, "offset": query.offset},
            )
        ).mappings()
        return Page(
            items=[model.model_validate(dict(row)) for row in rows],
            total=total or 0,
            limit=query.limit,
            offset=query.offset,
        )

    def _operations(self, query: OperationsQuery | ZoneWorkloadQuery) -> dict[str, object]:
        return {"as_of": query.as_of or datetime.now(UTC), "zone_id": query.destination_zone_id}

    def _period(self, query: ReportPeriod, city_timezone: str) -> dict[str, object]:
        timezone = ZoneInfo(city_timezone)
        return {
            "start": datetime.combine(query.date_from, time.min, timezone),
            "end": datetime.combine(query.date_to, time.min, timezone),
        }


@lru_cache
def report_sql(name: str) -> str:
    """Read a repository-owned SQL template."""
    sql = Path(__file__).resolve().parents[3] / "sql" / "queries" / f"{name}.sql"
    return sql.read_text(encoding="utf-8").strip()
