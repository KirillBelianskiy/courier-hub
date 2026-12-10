"""HTTP contracts for zones."""

from typing import Annotated

from fastapi import APIRouter, Query

from app.common.pagination import Page
from app.common.schemas import EntityId
from app.core.dependencies import CustomerOrDispatcherActor, DispatcherActor
from app.core.http import error_responses
from app.modules.dependencies import ZoneServiceDep
from app.modules.zones.schemas import ZoneCreate, ZoneQuery, ZoneRead, ZoneUpdate

router = APIRouter(prefix="/zones", tags=["Zones"])


@router.post(
    "",
    status_code=201,
    responses=error_responses(401, 403, 409, 503),
    openapi_extra={"x-roles": ["DISPATCHER"]},
)
async def create_zone(
    actor: DispatcherActor, payload: ZoneCreate, service: ZoneServiceDep
) -> ZoneRead:
    """Create a service zone with a unique code."""
    return await service.create_zone(actor, payload)


@router.get(
    "",
    status_code=200,
    responses=error_responses(401, 403, 503),
    openapi_extra={"x-roles": ["CUSTOMER", "DISPATCHER"]},
)
async def list_zones(
    actor: CustomerOrDispatcherActor, query: Annotated[ZoneQuery, Query()], service: ZoneServiceDep
) -> Page[ZoneRead]:
    """List active customer zones or the dispatcher catalog."""
    return await service.get_zones(actor, query)


@router.get(
    "/{id}",
    status_code=200,
    responses=error_responses(401, 403, 404, 503),
    openapi_extra={"x-roles": ["CUSTOMER", "DISPATCHER"]},
)
async def get_zone(
    actor: CustomerOrDispatcherActor, id: EntityId, service: ZoneServiceDep
) -> ZoneRead:
    """Read a visible service zone."""
    return await service.get_zone(actor, id)


@router.put(
    "/{id}",
    status_code=200,
    responses=error_responses(401, 403, 404, 503),
    openapi_extra={"x-roles": ["DISPATCHER"]},
)
async def update_zone(
    actor: DispatcherActor, id: EntityId, payload: ZoneUpdate, service: ZoneServiceDep
) -> ZoneRead:
    """Update the display name and activation state."""
    return await service.update_zone(actor, id, payload)
