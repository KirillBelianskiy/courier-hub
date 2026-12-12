"""Operational queues, analytical filters and result DTOs."""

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
    """Scope the operational queues to a destination zone and evaluation instant."""

    destination_zone_id: EntityId | None = None
    as_of: EvaluationTime = None
    sort: Literal["id", "created_at", "due_at"] = "due_at"


class ReportPeriod(PageQuery):
    """Scope a report to local calendar days in a half-open range."""

    date_from: date = Field(description="Первый день по времени города")
    date_to: date = Field(description="Правая граница, день исключён")
    sort: Literal["report_order"] = "report_order"


class CourierRankingQuery(ReportPeriod):
    """Include couriers with enough observed deliveries for comparison."""

    min_attempts: Annotated[int, Field(ge=1, le=2_147_483_647)] = 3


class ZoneWorkloadQuery(PageQuery):
    """Evaluate deadlines against the current destination zone backlog."""

    destination_zone_id: EntityId | None = None
    as_of: EvaluationTime = None
    sort: Literal["zone_id", "overdue_orders", "open_orders"] = "overdue_orders"


class ActiveDeliveryRow(OrderSummary):
    """Identify an active reservation or picked-up delivery and its route."""

    assignment_id: EntityId
    courier_id: EntityId
    picked_up_at: AwareDatetime | None
    pickup_location: str
    dropoff_location: str
    is_overdue: bool


class PendingOrderRow(OrderSummary):
    """Describe an order waiting for a dispatcher assignment."""

    waiting_minutes: Decimal
    parcel_count: int
    total_weight_kg: Decimal
    is_overdue: bool


class CourierPerformanceRow(ReadModel):
    """Count completed and failed deliveries for the actual courier."""

    courier_id: EntityId
    successful: int
    failed: int
    success_pct: Decimal


class OnTimeDeliveryRow(ReadModel):
    """Measure on-time successful deliveries by destination zone and service type."""

    destination_zone_id: EntityId
    service_level_id: EntityId
    delivered: int
    on_time: int
    on_time_pct: Decimal


class AverageDeliveryTimeRow(ReadModel):
    """Summarize elapsed order-to-completion time by service level."""

    service_level_id: EntityId
    delivered: int
    average_minutes: Decimal


class CourierRankingRow(CourierPerformanceRow):
    """Rank qualifying couriers using historical terminal outcomes."""

    rank: int
    on_time_successful: int


class DailyDeliveryRow(ReadModel):
    """Show daily terminal outcomes and their change from the preceding day."""

    day: date
    successful: int
    failed: int
    total: int
    change_from_previous_day: int | None
    running_total: int


class ZoneWorkloadRow(ReadModel):
    """Show the open queue and overdue subset for each destination zone."""

    zone_id: EntityId
    waiting_orders: int
    assigned_orders: int
    in_transit_orders: int
    open_orders: int
    overdue_orders: int
    available_couriers: int


class RefreshResult(ReadModel):
    """Record the materialized view refresh completion time."""

    view_name: Literal["mv_zone_daily_statistics"]
    refreshed_at: AwareDatetime
