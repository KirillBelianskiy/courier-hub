"""Схемы очередей, фильтров и отчётов."""

from datetime import date
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import AwareDatetime, Field

from app.common.pagination import PageQuery
from app.common.schemas import EntityId, ReadModel
from app.modules.orders.schemas import OrderSummary

EvaluationTime = Annotated[
    AwareDatetime | None,
    Field(
        description="Момент сравнения со сроком и расчёта ожидания. "
        "По умолчанию сейчас. Статусы и доступность всегда текущие."
    ),
]


class OperationsQuery(PageQuery):
    """Фильтры очереди по зоне назначения и времени оценки просрочки."""

    destination_zone_id: EntityId | None = None
    as_of: EvaluationTime = None
    sort: Literal["id", "created_at", "due_at"] = "due_at"


class ReportPeriod(PageQuery):
    """Границы отчёта по местным календарным дням с исключением последнего дня."""

    date_from: date = Field(description="Первый день по времени города")
    date_to: date = Field(description="Правая граница, день исключён")
    sort: Literal["report_order"] = "report_order"


class CourierRankingQuery(ReportPeriod):
    """Минимальное число доставок для включения курьера в рейтинг."""

    min_attempts: Annotated[int, Field(ge=1, le=2_147_483_647)] = 3


class ZoneWorkloadQuery(PageQuery):
    """Фильтры текущей нагрузки и времени оценки просрочки по зонам."""

    destination_zone_id: EntityId | None = None
    as_of: EvaluationTime = None
    sort: Literal["zone_id", "overdue_orders", "open_orders"] = "overdue_orders"


class ActiveDeliveryRow(OrderSummary):
    """Активная доставка, её назначение и маршрут."""

    assignment_id: EntityId
    courier_id: EntityId
    picked_up_at: AwareDatetime | None
    pickup_location: str
    dropoff_location: str
    is_overdue: bool


class PendingOrderRow(OrderSummary):
    """Заказ, ожидающий назначения диспетчером."""

    waiting_minutes: Decimal
    parcel_count: int
    total_weight_kg: Decimal
    is_overdue: bool


class CourierPerformanceRow(ReadModel):
    """Число успешных и неудачных доставок фактического исполнителя."""

    courier_id: EntityId
    successful: int
    failed: int
    success_pct: Decimal


class OnTimeDeliveryRow(ReadModel):
    """Доля успешных доставок в срок по зоне назначения и тарифу."""

    destination_zone_id: EntityId
    service_level_id: EntityId
    delivered: int
    on_time: int
    on_time_pct: Decimal


class AverageDeliveryTimeRow(ReadModel):
    """Среднее время от создания заказа до вручения по тарифу."""

    service_level_id: EntityId
    delivered: int
    average_minutes: Decimal


class CourierRankingRow(CourierPerformanceRow):
    """Позиция курьера в рейтинге по итогам доставок."""

    rank: int
    on_time_successful: int


class DailyDeliveryRow(ReadModel):
    """Итоги доставок за день и изменение к предыдущему дню."""

    day: date
    successful: int
    failed: int
    total: int
    change_from_previous_day: int | None
    running_total: int


class ZoneWorkloadRow(ReadModel):
    """Текущая очередь заказов и просрочки по зоне назначения."""

    zone_id: EntityId
    waiting_orders: int
    assigned_orders: int
    in_transit_orders: int
    open_orders: int
    overdue_orders: int
    available_couriers: int


class RefreshResult(ReadModel):
    """Время завершения обновления материализованного представления."""

    view_name: Literal["mv_zone_daily_statistics"]
    refreshed_at: AwareDatetime
