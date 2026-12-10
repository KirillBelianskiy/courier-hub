"""HTTP contracts for couriers."""

from typing import Annotated

from fastapi import APIRouter, Query, Response

from app.common.pagination import Page
from app.common.schemas import EntityId
from app.core.dependencies import DispatcherActor
from app.core.http import error_responses
from app.modules.couriers.schemas import (
    AvailabilityUpdate,
    AvailableCourierQuery,
    CourierCreate,
    CourierQuery,
    CourierRead,
    CourierUpdate,
)
from app.modules.dependencies import CourierServiceDep

router = APIRouter(prefix="/couriers", tags=["Couriers"])


@router.post(
    "",
    status_code=201,
    responses=error_responses(400, 401, 403, 404, 409, 503),
    openapi_extra={"x-roles": ["DISPATCHER"]},
)
async def create_courier(
    actor: DispatcherActor, payload: CourierCreate, service: CourierServiceDep
) -> CourierRead:
    """Create a courier account, profile and initial zone memberships."""
    return await service.create_courier(actor, payload)


@router.get(
    "",
    status_code=200,
    responses=error_responses(401, 403, 503),
    openapi_extra={"x-roles": ["DISPATCHER"]},
)
async def list_couriers(
    actor: DispatcherActor, query: Annotated[CourierQuery, Query()], service: CourierServiceDep
) -> Page[CourierRead]:
    """List courier profiles by availability and zone membership."""
    return await service.get_couriers(actor, query)


@router.get(
    "/available",
    status_code=200,
    responses=error_responses(401, 403, 404, 503),
    openapi_extra={"x-roles": ["DISPATCHER"]},
)
async def list_available_couriers(
    actor: DispatcherActor,
    query: Annotated[AvailableCourierQuery, Query()],
    service: CourierServiceDep,
) -> Page[CourierRead]:
    """List eligible couriers for an optional order."""
    return await service.get_available_couriers(actor, query)


@router.get(
    "/{id}",
    status_code=200,
    responses=error_responses(401, 403, 404, 503),
    openapi_extra={"x-roles": ["DISPATCHER"]},
)
async def get_courier(
    actor: DispatcherActor, id: EntityId, service: CourierServiceDep
) -> CourierRead:
    """Read a courier profile and its zones."""
    return await service.get_courier(actor, id)


@router.put(
    "/{id}",
    status_code=200,
    responses=error_responses(401, 403, 404, 503),
    openapi_extra={"x-roles": ["DISPATCHER"]},
)
async def update_courier(
    actor: DispatcherActor, id: EntityId, payload: CourierUpdate, service: CourierServiceDep
) -> CourierRead:
    """Update the courier profile's display name."""
    return await service.update_courier(actor, id, payload)


@router.put(
    "/{id}/availability",
    status_code=200,
    responses=error_responses(401, 403, 404, 503),
    openapi_extra={"x-roles": ["DISPATCHER"]},
)
async def set_availability(
    actor: DispatcherActor, id: EntityId, payload: AvailabilityUpdate, service: CourierServiceDep
) -> CourierRead:
    """Set acceptance of new assignments."""
    return await service.set_availability(actor, id, is_available=payload.is_available)


@router.put(
    "/{id}/zones/{zone_id}",
    status_code=200,
    responses=error_responses(400, 401, 403, 404, 503),
    openapi_extra={"x-roles": ["DISPATCHER"]},
)
async def assign_zone(
    actor: DispatcherActor, id: EntityId, zone_id: EntityId, service: CourierServiceDep
) -> CourierRead:
    """Ensure the courier belongs to the selected active zone."""
    return await service.assign_zone(actor, id, zone_id)


@router.delete(
    "/{id}/zones/{zone_id}",
    status_code=204,
    response_class=Response,
    responses=error_responses(401, 403, 404, 409, 503),
    openapi_extra={"x-roles": ["DISPATCHER"]},
)
async def remove_zone(
    actor: DispatcherActor, id: EntityId, zone_id: EntityId, service: CourierServiceDep
) -> None:
    """Remove a zone membership subject to active work."""
    return await service.remove_zone(actor, id, zone_id)
