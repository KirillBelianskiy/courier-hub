"""HTTP contracts for deliveries."""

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
    status_code=200,
    responses=error_responses(401, 403, 503),
    openapi_extra={"x-roles": ["COURIER"]},
)
async def delivery_history(
    actor: CourierActor,
    query: Annotated[DeliveryHistoryQuery, Query()],
    service: DeliveryServiceDep,
) -> Page[DeliveryAttemptRead]:
    """List outcomes recorded by the acting courier."""
    return await service.get_delivery_history(actor, query)


@router.post(
    "/{order_id}/pickup",
    status_code=200,
    responses=error_responses(401, 403, 404, 409, 503),
    openapi_extra={"x-roles": ["COURIER"]},
)
async def confirm_pickup(
    actor: CourierActor, order_id: EntityId, service: DeliveryServiceDep
) -> AssignmentRead:
    """Confirm pickup of all parcels on the courier's assignment."""
    return await service.confirm_pickup(actor, order_id)


@router.post(
    "/{order_id}/complete",
    status_code=201,
    responses=error_responses(401, 403, 404, 409, 503),
    openapi_extra={"x-roles": ["COURIER"]},
)
async def complete_delivery(
    actor: CourierActor, order_id: EntityId, service: DeliveryServiceDep
) -> DeliveryAttemptRead:
    """Record successful handover and release the courier."""
    return await service.complete_delivery(actor, order_id)


@router.post(
    "/{order_id}/fail",
    status_code=201,
    responses=error_responses(400, 401, 403, 404, 409, 503),
    openapi_extra={"x-roles": ["COURIER"]},
)
async def fail_delivery(
    actor: CourierActor, order_id: EntityId, payload: DeliveryFailure, service: DeliveryServiceDep
) -> DeliveryAttemptRead:
    """Record failure after the parcels have been returned to their sender."""
    return await service.fail_delivery(actor, order_id, payload)
