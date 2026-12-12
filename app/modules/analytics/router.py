"""HTTP contracts for analytics."""

from typing import Annotated

from fastapi import APIRouter, Query

from app.common.pagination import Page, PageQuery
from app.core.dependencies import DispatcherActor
from app.core.http import error_responses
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
from app.modules.dependencies import AnalyticsServiceDep

router = APIRouter(prefix="/analytics", tags=["Analytics"])


@router.get(
    "/active-deliveries",
    status_code=200,
    responses=error_responses(401, 403, 404, 503),
    openapi_extra={"x-roles": ["DISPATCHER"]},
)
async def active_deliveries(
    actor: DispatcherActor,
    query: Annotated[OperationsQuery, Query()],
    service: AnalyticsServiceDep,
) -> Page[ActiveDeliveryRow]:
    """List assigned and picked-up deliveries and overdue flags."""
    return await service.get_active_deliveries(actor, query)


@router.get(
    "/pending-orders",
    status_code=200,
    responses=error_responses(401, 403, 404, 503),
    openapi_extra={"x-roles": ["DISPATCHER"]},
)
async def pending_orders(
    actor: DispatcherActor,
    query: Annotated[OperationsQuery, Query()],
    service: AnalyticsServiceDep,
) -> Page[PendingOrderRow]:
    """List orders awaiting an assignment with parcel totals."""
    return await service.get_pending_orders(actor, query)


@router.get(
    "/courier-performance",
    status_code=200,
    responses=error_responses(400, 401, 403, 503),
    openapi_extra={"x-roles": ["DISPATCHER"]},
)
async def courier_performance(
    actor: DispatcherActor, query: Annotated[ReportPeriod, Query()], service: AnalyticsServiceDep
) -> Page[CourierPerformanceRow]:
    """Summarize outcomes credited to each actual courier."""
    return await service.get_courier_performance(actor, query)


@router.get(
    "/on-time",
    status_code=200,
    responses=error_responses(400, 401, 403, 503),
    openapi_extra={"x-roles": ["DISPATCHER"]},
)
async def on_time_delivery_statistics(
    actor: DispatcherActor, query: Annotated[ReportPeriod, Query()], service: AnalyticsServiceDep
) -> Page[OnTimeDeliveryRow]:
    """Measure on-time deliveries by destination zone and service level."""
    return await service.get_on_time_delivery_statistics(actor, query)


@router.get(
    "/average-delivery-time",
    status_code=200,
    responses=error_responses(400, 401, 403, 503),
    openapi_extra={"x-roles": ["DISPATCHER"]},
)
async def average_delivery_time(
    actor: DispatcherActor, query: Annotated[ReportPeriod, Query()], service: AnalyticsServiceDep
) -> Page[AverageDeliveryTimeRow]:
    """Measure elapsed time from order creation to delivery."""
    return await service.get_average_delivery_time(actor, query)


@router.get(
    "/courier-ranking",
    status_code=200,
    responses=error_responses(400, 401, 403, 503),
    openapi_extra={"x-roles": ["DISPATCHER"]},
)
async def courier_ranking(
    actor: DispatcherActor,
    query: Annotated[CourierRankingQuery, Query()],
    service: AnalyticsServiceDep,
) -> Page[CourierRankingRow]:
    """Rank couriers with sufficient completed work."""
    return await service.get_courier_ranking(actor, query)


@router.get(
    "/daily-dynamics",
    status_code=200,
    responses=error_responses(400, 401, 403, 503),
    openapi_extra={"x-roles": ["DISPATCHER"]},
)
async def daily_dynamics(
    actor: DispatcherActor, query: Annotated[ReportPeriod, Query()], service: AnalyticsServiceDep
) -> Page[DailyDeliveryRow]:
    """Show day-by-day delivery totals and their changes."""
    return await service.get_daily_delivery_dynamics(actor, query)


@router.get(
    "/zone-workload",
    status_code=200,
    responses=error_responses(401, 403, 404, 503),
    openapi_extra={"x-roles": ["DISPATCHER"]},
)
async def zone_workload(
    actor: DispatcherActor,
    query: Annotated[ZoneWorkloadQuery, Query()],
    service: AnalyticsServiceDep,
) -> Page[ZoneWorkloadRow]:
    """Show current workload and overdue orders by destination zone."""
    return await service.get_zone_workload(actor, query)


@router.post(
    "/views/refresh",
    status_code=200,
    responses=error_responses(401, 403, 409, 503),
    openapi_extra={"x-roles": ["DISPATCHER"]},
)
async def refresh_materialized_views(
    actor: DispatcherActor, service: AnalyticsServiceDep
) -> RefreshResult:
    """Refresh the daily zone materialized view in a standalone transaction."""
    return await service.refresh_materialized_views(actor)


@router.get(
    "/courier-performance/lifetime",
    responses=error_responses(401, 403, 503),
    openapi_extra={"x-roles": ["DISPATCHER"]},
)
async def lifetime_performance(
    actor: DispatcherActor,
    query: Annotated[PageQuery, Query()],
    service: AnalyticsServiceDep,
) -> Page[CourierPerformanceRow]:
    """Read lifetime courier metrics from the standard PostgreSQL view."""
    return await service.get_lifetime_performance(actor, query)
