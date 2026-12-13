"""HTTP-маршруты выполнения доставки."""

from typing import Annotated

from fastapi import APIRouter, Query

from app.common.pagination import Page
from app.common.schemas import EntityId
from app.core.dependencies import CourierActor
from app.core.http import error_responses
from app.modules.assignments.schemas import AssignmentRead
from app.modules.deliveries.schemas import (
    DeliveryAttemptRead,
    DeliveryFailure,
    DeliveryHistoryQuery,
)
from app.modules.dependencies import DeliveryServiceDep

router = APIRouter(prefix="/deliveries", tags=["Deliveries"])


@router.get(
    "/history",
    summary="Мои результаты",
    status_code=200,
    responses=error_responses(401, 403, 503),
    openapi_extra={"x-roles": ["COURIER"]},
)
async def delivery_history(
    actor: CourierActor,
    query: Annotated[DeliveryHistoryQuery, Query()],
    service: DeliveryServiceDep,
) -> Page[DeliveryAttemptRead]:
    """Доступ — COURIER.

    Учитываются только фактически завершённые этим курьером доставки.
    """
    return await service.get_delivery_history(actor, query)


@router.post(
    "/{order_id}/pickup",
    summary="Подтвердить забор",
    status_code=200,
    responses=error_responses(401, 403, 404, 409, 503),
    openapi_extra={"x-roles": ["COURIER"]},
)
async def confirm_pickup(
    actor: CourierActor, order_id: EntityId, service: DeliveryServiceDep
) -> AssignmentRead:
    """Доступ — COURIER.

    Все посылки получены. Заказ переходит в IN_TRANSIT.
    """
    return await service.confirm_pickup(actor, order_id)


@router.post(
    "/{order_id}/complete",
    summary="Подтвердить вручение",
    status_code=201,
    responses=error_responses(401, 403, 404, 409, 503),
    openapi_extra={"x-roles": ["COURIER"]},
)
async def complete_delivery(
    actor: CourierActor, order_id: EntityId, service: DeliveryServiceDep
) -> DeliveryAttemptRead:
    """Доступ — COURIER.

    После забора фиксирует DELIVERED и освобождает курьера.
    """
    return await service.complete_delivery(actor, order_id)


@router.post(
    "/{order_id}/fail",
    summary="Зарегистрировать неудачу и возврат",
    status_code=201,
    responses=error_responses(400, 401, 403, 404, 409, 503),
    openapi_extra={"x-roles": ["COURIER"]},
)
async def fail_delivery(
    actor: CourierActor, order_id: EntityId, payload: DeliveryFailure, service: DeliveryServiceDep
) -> DeliveryAttemptRead:
    """Доступ — COURIER.

    Только после возврата отправителю. Нужны причина и returned_to_sender=true.
    """
    return await service.fail_delivery(actor, order_id, payload)
