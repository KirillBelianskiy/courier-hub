"""Запросы аналитики."""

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
    """Репозиторий отчётов на основе SQL и представлений."""

    session: AsyncSession

    async def get_active_deliveries(self, query: OperationsQuery) -> Page[ActiveDeliveryRow]:
        """Возвращает назначенные доставки и доставки в пути с курьерами и признаком просрочки."""
        return await self._page(
            "active_deliveries",
            ActiveDeliveryRow,
            query,
            self._operations(query),
            {"id": "id", "created_at": "created_at", "due_at": "due_at"}[query.sort],
            "id",
        )

    async def get_pending_orders(self, query: OperationsQuery) -> Page[PendingOrderRow]:
        """Возвращает заказы без назначения с итогами по посылкам."""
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
        """Подсчитывает успешные и неудачные доставки по фактическим исполнителям."""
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
        """Группирует успешные доставки в срок по зонам назначения и тарифам."""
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
        """Вычисляет среднее время от создания заказа до вручения."""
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
        """Ранжирует курьеров по успешности и вручениям в срок за период."""
        return await self._page(
            "courier_ranking",
            CourierRankingRow,
            query,
            self._period(query, city_timezone) | {"min_attempts": query.min_attempts},
            "rank",
            "courier_id",
        )

    async def get_daily_delivery_dynamics(self, query: ReportPeriod) -> Page[DailyDeliveryRow]:
        """Возвращает итоги доставок по дням и изменение к предыдущему дню."""
        return await self._page(
            "daily_delivery_dynamics",
            DailyDeliveryRow,
            query,
            {"date_from": query.date_from, "date_to": query.date_to},
            "day",
        )

    async def get_zone_workload(self, query: ZoneWorkloadQuery) -> Page[ZoneWorkloadRow]:
        """Подсчитывает открытые и просроченные заказы по зонам назначения."""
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
        """Обновляет материализованное представление через функцию базы данных."""
        result = await self.session.execute(text("SELECT courier.refresh_zone_daily_statistics()"))
        return RefreshResult(
            view_name="mv_zone_daily_statistics", refreshed_at=result.scalar_one()
        )

    async def get_lifetime_performance(self, query: PageQuery) -> Page[CourierPerformanceRow]:
        """Возвращает число доставок и долю успешных за всё время."""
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
    """Читает SQL-шаблон отчёта из репозитория."""
    sql = Path(__file__).resolve().parents[3] / "sql" / "queries" / f"{name}.sql"
    return sql.read_text(encoding="utf-8").strip()
