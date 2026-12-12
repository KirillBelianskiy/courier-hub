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
    summary="Назначить курьера",
    status_code=201,
    responses=error_responses(400, 401, 403, 404, 409, 503),
    openapi_extra={"x-roles": ["DISPATCHER"]},
)
async def assign_courier(
    actor: DispatcherActor, id: EntityId, payload: AssignCourier, service: AssignmentServiceDep
) -> AssignmentRead:
    """Доступ — DISPATCHER.

    Выберите user_id из GET /couriers/available. Сохраните id назначения.
    """
    return await service.assign_courier(actor, id, payload.courier_id)


@dispatch_router.post(
    "/orders/{id}/unassign",
    summary="Снять назначение",
    status_code=200,
    responses=error_responses(401, 403, 404, 409, 503),
    openapi_extra={"x-roles": ["DISPATCHER"]},
)
async def unassign_courier(
    actor: DispatcherActor, id: EntityId, payload: UnassignCourier, service: AssignmentServiceDep
) -> AssignmentRead:
    """Доступ — DISPATCHER.

    Нужен expected_assignment_id текущего назначения. После забора операция закрыта.
    """
    return await service.unassign_courier(actor, id, payload.expected_assignment_id)


@dispatch_router.post(
    "/orders/{id}/reassign",
    summary="Переназначить заказ",
    status_code=201,
    responses=error_responses(400, 401, 403, 404, 409, 503),
    openapi_extra={"x-roles": ["DISPATCHER"]},
)
async def reassign_courier(
    actor: DispatcherActor, id: EntityId, payload: ReassignCourier, service: AssignmentServiceDep
) -> AssignmentRead:
    """Доступ — DISPATCHER.

    Передайте ID текущего назначения и другого курьера. Ошибка сохраняет прежний резерв.
    """
    return await service.reassign_courier(
        actor, id, payload.expected_assignment_id, payload.courier_id
    )


@dispatch_router.get(
    "/orders/{id}/assignment",
    summary="Текущее назначение",
    status_code=200,
    responses=error_responses(401, 403, 404, 503),
    openapi_extra={"x-roles": ["DISPATCHER"]},
)
async def active_assignment(
    actor: DispatcherActor, id: EntityId, service: AssignmentServiceDep
) -> AssignmentRead:
    """Доступ — DISPATCHER.

    Возвращает ID для снятия или переназначения.
    """
    return await service.get_active_assignment(actor, id)


@dispatch_router.get(
    "/orders/{id}/assignments",
    summary="История назначений",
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
    """Доступ — DISPATCHER.

    Показывает также закрытые назначения и причины закрытия.
    """
    return await service.get_assignment_history(actor, id, query)


@courier_router.get(
    "/assignments",
    summary="Мои назначения",
    status_code=200,
    responses=error_responses(401, 403, 503),
    openapi_extra={"x-roles": ["COURIER"]},
)
async def courier_assignments(
    actor: CourierActor, query: Annotated[AssignmentQuery, Query()], service: AssignmentServiceDep
) -> Page[AssignmentRead]:
    """Доступ — COURIER.

    Для текущей работы задайте active_only=true.
    """
    return await service.get_courier_assignments(actor, query)
