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
    summary="Активные доставки",
    status_code=200,
    responses=error_responses(401, 403, 404, 503),
    openapi_extra={"x-roles": ["DISPATCHER"]},
)
async def active_deliveries(
    actor: DispatcherActor,
    query: Annotated[OperationsQuery, Query()],
    service: AnalyticsServiceDep,
) -> Page[ActiveDeliveryRow]:
    """Доступ — DISPATCHER.

    Назначенные и забранные заказы с признаком просрочки.
    """
    return await service.get_active_deliveries(actor, query)


@router.get(
    "/pending-orders",
    summary="Очередь назначения",
    status_code=200,
    responses=error_responses(401, 403, 404, 503),
    openapi_extra={"x-roles": ["DISPATCHER"]},
)
async def pending_orders(
    actor: DispatcherActor,
    query: Annotated[OperationsQuery, Query()],
    service: AnalyticsServiceDep,
) -> Page[PendingOrderRow]:
    """Доступ — DISPATCHER.

    Текущие заказы CREATED с весом, числом посылок и временем ожидания.
    """
    return await service.get_pending_orders(actor, query)


@router.get(
    "/courier-performance",
    summary="Результативность за период",
    status_code=200,
    responses=error_responses(400, 401, 403, 503),
    openapi_extra={"x-roles": ["DISPATCHER"]},
)
async def courier_performance(
    actor: DispatcherActor, query: Annotated[ReportPeriod, Query()], service: AnalyticsServiceDep
) -> Page[CourierPerformanceRow]:
    """Доступ — DISPATCHER.

    Учитывает курьера, который завершил доставку.
    """
    return await service.get_courier_performance(actor, query)


@router.get(
    "/on-time",
    summary="Соблюдение сроков",
    status_code=200,
    responses=error_responses(400, 401, 403, 503),
    openapi_extra={"x-roles": ["DISPATCHER"]},
)
async def on_time_delivery_statistics(
    actor: DispatcherActor, query: Annotated[ReportPeriod, Query()], service: AnalyticsServiceDep
) -> Page[OnTimeDeliveryRow]:
    """Доступ — DISPATCHER.

    Вручение ровно в срок засчитывается. Группировка по зоне и тарифу.
    """
    return await service.get_on_time_delivery_statistics(actor, query)


@router.get(
    "/average-delivery-time",
    summary="Среднее время вручения",
    status_code=200,
    responses=error_responses(400, 401, 403, 503),
    openapi_extra={"x-roles": ["DISPATCHER"]},
)
async def average_delivery_time(
    actor: DispatcherActor, query: Annotated[ReportPeriod, Query()], service: AnalyticsServiceDep
) -> Page[AverageDeliveryTimeRow]:
    """Доступ — DISPATCHER.

    Минуты от создания до успешной доставки по тарифам.
    """
    return await service.get_average_delivery_time(actor, query)


@router.get(
    "/courier-ranking",
    summary="Рейтинг курьеров",
    status_code=200,
    responses=error_responses(400, 401, 403, 503),
    openapi_extra={"x-roles": ["DISPATCHER"]},
)
async def courier_ranking(
    actor: DispatcherActor,
    query: Annotated[CourierRankingQuery, Query()],
    service: AnalyticsServiceDep,
) -> Page[CourierRankingRow]:
    """Доступ — DISPATCHER.

    Сравнивает число вручений, долю успеха и количество вручений в срок.
    """
    return await service.get_courier_ranking(actor, query)


@router.get(
    "/daily-dynamics",
    summary="Динамика по дням",
    status_code=200,
    responses=error_responses(400, 401, 403, 503),
    openapi_extra={"x-roles": ["DISPATCHER"]},
)
async def daily_dynamics(
    actor: DispatcherActor, query: Annotated[ReportPeriod, Query()], service: AnalyticsServiceDep
) -> Page[DailyDeliveryRow]:
    """Доступ — DISPATCHER.

    Читает последний снимок. Перед показом вызовите POST /analytics/views/refresh.
    """
    return await service.get_daily_delivery_dynamics(actor, query)


@router.get(
    "/zone-workload",
    summary="Нагрузка по зонам",
    status_code=200,
    responses=error_responses(401, 403, 404, 503),
    openapi_extra={"x-roles": ["DISPATCHER"]},
)
async def zone_workload(
    actor: DispatcherActor,
    query: Annotated[ZoneWorkloadQuery, Query()],
    service: AnalyticsServiceDep,
) -> Page[ZoneWorkloadRow]:
    """Доступ — DISPATCHER.

    Текущие заказы по зонам назначения и число свободных курьеров.
    """
    return await service.get_zone_workload(actor, query)


@router.post(
    "/views/refresh",
    summary="Обновить дневную статистику",
    status_code=200,
    responses=error_responses(401, 403, 409, 503),
    openapi_extra={"x-roles": ["DISPATCHER"]},
)
async def refresh_materialized_views(
    actor: DispatcherActor, service: AnalyticsServiceDep
) -> RefreshResult:
    """Доступ — DISPATCHER.

    Параллельное обновление вернёт 409.
    """
    return await service.refresh_materialized_views(actor)


@router.get(
    "/courier-performance/lifetime",
    summary="Итоги за всё время",
    responses=error_responses(401, 403, 503),
    openapi_extra={"x-roles": ["DISPATCHER"]},
)
async def lifetime_performance(
    actor: DispatcherActor,
    query: Annotated[PageQuery, Query()],
    service: AnalyticsServiceDep,
) -> Page[CourierPerformanceRow]:
    """Доступ — DISPATCHER.

    Обычное представление учитывает новые результаты сразу.
    """
    return await service.get_lifetime_performance(actor, query)
