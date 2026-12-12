"""HTTP contracts for service levels."""

from typing import Annotated

from fastapi import APIRouter, Query

from app.common.pagination import Page
from app.common.schemas import EntityId
from app.core.dependencies import CustomerOrDispatcherActor, DispatcherActor
from app.core.http import error_responses
from app.modules.dependencies import ServiceLevelServiceDep
from app.modules.service_levels.schemas import (
    ServiceLevelCreate,
    ServiceLevelQuery,
    ServiceLevelRead,
    ServiceLevelUpdate,
)

router = APIRouter(prefix="/service-levels", tags=["Service levels"])


@router.post(
    "",
    summary="Создать тариф",
    status_code=201,
    responses=error_responses(401, 403, 409, 503),
    openapi_extra={"x-roles": ["DISPATCHER"]},
)
async def create_service_level(
    actor: DispatcherActor, payload: ServiceLevelCreate, service: ServiceLevelServiceDep
) -> ServiceLevelRead:
    """Доступ — DISPATCHER.

    Задайте срок в минутах и суммарный лимит веса в килограммах.
    """
    return await service.create_service_level(actor, payload)


@router.get(
    "",
    summary="Список тарифов",
    status_code=200,
    responses=error_responses(401, 403, 503),
    openapi_extra={"x-roles": ["CUSTOMER", "DISPATCHER"]},
)
async def list_service_levels(
    actor: CustomerOrDispatcherActor,
    query: Annotated[ServiceLevelQuery, Query()],
    service: ServiceLevelServiceDep,
) -> Page[ServiceLevelRead]:
    """Доступ — CUSTOMER, DISPATCHER.

    Клиенту доступны только действующие предложения.
    """
    return await service.get_service_levels(actor, query)


@router.get(
    "/{id}",
    summary="Условия тарифа",
    status_code=200,
    responses=error_responses(401, 403, 404, 503),
    openapi_extra={"x-roles": ["CUSTOMER", "DISPATCHER"]},
)
async def get_service_level(
    actor: CustomerOrDispatcherActor, id: EntityId, service: ServiceLevelServiceDep
) -> ServiceLevelRead:
    """Доступ — CUSTOMER, DISPATCHER.

    Показывает срок и максимальную массу.
    """
    return await service.get_service_level(actor, id)


@router.put(
    "/{id}",
    summary="Изменить тариф",
    status_code=200,
    responses=error_responses(401, 403, 404, 409, 503),
    openapi_extra={"x-roles": ["DISPATCHER"]},
)
async def update_service_level(
    actor: DispatcherActor,
    id: EntityId,
    payload: ServiceLevelUpdate,
    service: ServiceLevelServiceDep,
) -> ServiceLevelRead:
    """Доступ — DISPATCHER.

    После первого заказа срок и вес фиксируются. Создайте новый тариф.
    """
    return await service.update_service_level(actor, id, payload)
