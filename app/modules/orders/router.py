"""HTTP contracts for orders."""

from typing import Annotated

from fastapi import APIRouter, Query

from app.common.pagination import Page, PageQuery
from app.common.schemas import EntityId
from app.core.dependencies import CurrentActor, CustomerActor
from app.core.http import error_responses
from app.modules.deliveries.schemas import DeliveryAttemptRead
from app.modules.dependencies import OrderServiceDep
from app.modules.orders.schemas import (
    OrderCreate,
    OrderQuery,
    OrderRead,
    OrderStatusRead,
    OrderSummary,
    OrderUpdate,
)

router = APIRouter(prefix="/orders", tags=["Orders"])


@router.post(
    "",
    summary="Оформить заказ",
    status_code=201,
    responses=error_responses(400, 401, 403, 404, 409, 503),
    openapi_extra={"x-roles": ["CUSTOMER"]},
)
async def create_order(
    actor: CustomerActor, payload: OrderCreate, service: OrderServiceDep
) -> OrderRead:
    """Доступ — CUSTOMER.

    Возьмите два ID из GET /addresses и тариф из GET /service-levels. Сохраните id заказа.
    """
    return await service.create_order(actor, payload)


@router.get(
    "",
    summary="Доступные заказы",
    status_code=200,
    responses=error_responses(401, 503),
    openapi_extra={"x-roles": ["CUSTOMER", "COURIER", "DISPATCHER"]},
)
async def list_orders(
    actor: CurrentActor, query: Annotated[OrderQuery, Query()], service: OrderServiceDep
) -> Page[OrderSummary]:
    """Доступ — CUSTOMER, COURIER, DISPATCHER.

    Клиент видит свои, курьер — активные и выполненные им, диспетчер — все.
    """
    return await service.get_orders(actor, query)


@router.get(
    "/{id}",
    summary="Карточка заказа",
    status_code=200,
    responses=error_responses(401, 404, 503),
    openapi_extra={"x-roles": ["CUSTOMER", "COURIER", "DISPATCHER"]},
)
async def get_order(actor: CurrentActor, id: EntityId, service: OrderServiceDep) -> OrderRead:
    """Доступ — CUSTOMER, COURIER, DISPATCHER.

    Включает посылки и обе версии адресов.
    """
    return await service.get_order(actor, id)


@router.put(
    "/{id}",
    summary="Заменить тариф и посылки",
    status_code=200,
    responses=error_responses(400, 401, 403, 404, 409, 503),
    openapi_extra={"x-roles": ["CUSTOMER"]},
)
async def update_order(
    actor: CustomerActor, id: EntityId, payload: OrderUpdate, service: OrderServiceDep
) -> OrderRead:
    """Доступ — CUSTOMER.

    Передайте полный состав до первого назначения.
    """
    return await service.update_order(actor, id, payload)


@router.post(
    "/{id}/cancel",
    summary="Отменить заказ",
    status_code=200,
    responses=error_responses(401, 403, 404, 409, 503),
    openapi_extra={"x-roles": ["CUSTOMER"]},
)
async def cancel_order(
    actor: CustomerActor, id: EntityId, service: OrderServiceDep
) -> OrderSummary:
    """Доступ — CUSTOMER.

    До забора закрывает активное назначение и освобождает курьера.
    """
    return await service.cancel_order(actor, id)


@router.get(
    "/{id}/history",
    summary="История статусов",
    status_code=200,
    responses=error_responses(401, 404, 503),
    openapi_extra={"x-roles": ["CUSTOMER", "COURIER", "DISPATCHER"]},
)
async def get_order_history(
    actor: CurrentActor,
    id: EntityId,
    query: Annotated[PageQuery, Query()],
    service: OrderServiceDep,
) -> Page[OrderStatusRead]:
    """Доступ — CUSTOMER, COURIER, DISPATCHER.

    События отсортированы по ID. При замене курьера виден возврат в CREATED.
    """
    return await service.get_order_history(actor, id, query)


@router.get(
    "/{id}/result",
    summary="Итог доставки",
    responses=error_responses(401, 404, 503),
    openapi_extra={"x-roles": ["CUSTOMER", "COURIER", "DISPATCHER"]},
)
async def get_order_result(
    actor: CurrentActor, id: EntityId, service: OrderServiceDep
) -> DeliveryAttemptRead:
    """Доступ — CUSTOMER, COURIER, DISPATCHER.

    До завершения или при отмене возвращает 404.
    """
    return await service.get_order_result(actor, id)
