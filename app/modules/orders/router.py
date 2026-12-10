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
    status_code=201,
    responses=error_responses(400, 401, 403, 404, 409, 503),
    openapi_extra={"x-roles": ["CUSTOMER"]},
)
async def create_order(
    actor: CustomerActor, payload: OrderCreate, service: OrderServiceDep
) -> OrderRead:
    """Create an order and all of its parcels atomically."""
    return await service.create_order(actor, payload)


@router.get(
    "",
    status_code=200,
    responses=error_responses(401, 503),
    openapi_extra={"x-roles": ["CUSTOMER", "COURIER", "DISPATCHER"]},
)
async def list_orders(
    actor: CurrentActor, query: Annotated[OrderQuery, Query()], service: OrderServiceDep
) -> Page[OrderSummary]:
    """List orders visible to the acting account."""
    return await service.get_orders(actor, query)


@router.get(
    "/{id}",
    status_code=200,
    responses=error_responses(401, 404, 503),
    openapi_extra={"x-roles": ["CUSTOMER", "COURIER", "DISPATCHER"]},
)
async def get_order(actor: CurrentActor, id: EntityId, service: OrderServiceDep) -> OrderRead:
    """Read order details and historical address revisions."""
    return await service.get_order(actor, id)


@router.put(
    "/{id}",
    status_code=200,
    responses=error_responses(400, 401, 403, 404, 409, 503),
    openapi_extra={"x-roles": ["CUSTOMER"]},
)
async def update_order(
    actor: CustomerActor, id: EntityId, payload: OrderUpdate, service: OrderServiceDep
) -> OrderRead:
    """Replace service terms and parcels before the first assignment."""
    return await service.update_order(actor, id, payload)


@router.post(
    "/{id}/cancel",
    status_code=200,
    responses=error_responses(401, 403, 404, 409, 503),
    openapi_extra={"x-roles": ["CUSTOMER"]},
)
async def cancel_order(
    actor: CustomerActor, id: EntityId, service: OrderServiceDep
) -> OrderSummary:
    """Cancel the owned order before courier pickup."""
    return await service.cancel_order(actor, id)


@router.get(
    "/{id}/history",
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
    """Read the order's status history after a visibility check."""
    return await service.get_order_history(actor, id, query)


@router.get(
    "/{id}/result",
    responses=error_responses(401, 404, 503),
    openapi_extra={"x-roles": ["CUSTOMER", "COURIER", "DISPATCHER"]},
)
async def get_order_result(
    actor: CurrentActor, id: EntityId, service: OrderServiceDep
) -> DeliveryAttemptRead:
    """Read the terminal result for an order visible to this account."""
    return await service.get_order_result(actor, id)
