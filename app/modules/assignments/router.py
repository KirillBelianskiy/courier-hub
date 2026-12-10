"""HTTP contracts for assignments."""

from typing import Annotated

from fastapi import APIRouter, Query

from app.common.pagination import Page
from app.common.schemas import EntityId
from app.core.dependencies import CourierActor, DispatcherActor
from app.core.http import error_responses
from app.modules.assignments.schemas import (
    AssignCourier,
    AssignmentQuery,
    AssignmentRead,
    ReassignCourier,
    UnassignCourier,
)
from app.modules.dependencies import AssignmentServiceDep

dispatch_router = APIRouter(prefix="/dispatch", tags=["Dispatch"])
courier_router = APIRouter(prefix="/deliveries", tags=["Deliveries"])


@dispatch_router.post(
    "/orders/{id}/assign",
    status_code=201,
    responses=error_responses(400, 401, 403, 404, 409, 503),
    openapi_extra={"x-roles": ["DISPATCHER"]},
)
async def assign_courier(
    actor: DispatcherActor, id: EntityId, payload: AssignCourier, service: AssignmentServiceDep
) -> AssignmentRead:
    """Reserve the selected courier for the order."""
    return await service.assign_courier(actor, id, payload.courier_id)


@dispatch_router.post(
    "/orders/{id}/unassign",
    status_code=200,
    responses=error_responses(401, 403, 404, 409, 503),
    openapi_extra={"x-roles": ["DISPATCHER"]},
)
async def unassign_courier(
    actor: DispatcherActor, id: EntityId, payload: UnassignCourier, service: AssignmentServiceDep
) -> AssignmentRead:
    """Close the selected assignment before pickup."""
    return await service.unassign_courier(actor, id, payload.expected_assignment_id)


@dispatch_router.post(
    "/orders/{id}/reassign",
    status_code=201,
    responses=error_responses(400, 401, 403, 404, 409, 503),
    openapi_extra={"x-roles": ["DISPATCHER"]},
)
async def reassign_courier(
    actor: DispatcherActor, id: EntityId, payload: ReassignCourier, service: AssignmentServiceDep
) -> AssignmentRead:
    """Replace the selected active assignment before pickup."""
    return await service.reassign_courier(
        actor, id, payload.expected_assignment_id, payload.courier_id
    )


@dispatch_router.get(
    "/orders/{id}/assignment",
    status_code=200,
    responses=error_responses(401, 403, 404, 503),
    openapi_extra={"x-roles": ["DISPATCHER"]},
)
async def active_assignment(
    actor: DispatcherActor, id: EntityId, service: AssignmentServiceDep
) -> AssignmentRead:
    """Read the order's active assignment."""
    return await service.get_active_assignment(actor, id)


@dispatch_router.get(
    "/orders/{id}/assignments",
    status_code=200,
    responses=error_responses(401, 403, 404, 503),
    openapi_extra={"x-roles": ["DISPATCHER"]},
)
async def assignment_history(
    actor: DispatcherActor,
    id: EntityId,
    query: Annotated[AssignmentQuery, Query()],
    service: AssignmentServiceDep,
) -> Page[AssignmentRead]:
    """Read the order's assignment history."""
    return await service.get_assignment_history(actor, id, query)


@courier_router.get(
    "/assignments",
    status_code=200,
    responses=error_responses(401, 403, 503),
    openapi_extra={"x-roles": ["COURIER"]},
)
async def courier_assignments(
    actor: CourierActor, query: Annotated[AssignmentQuery, Query()], service: AssignmentServiceDep
) -> Page[AssignmentRead]:
    """Read assignments belonging to the acting courier."""
    return await service.get_courier_assignments(actor, query)
