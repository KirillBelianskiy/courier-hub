"""HTTP-маршруты зон обслуживания."""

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
    summary="Создать зону",
    status_code=201,
    responses=error_responses(401, 403, 409, 503),
    openapi_extra={"x-roles": ["DISPATCHER"]},
)
async def create_zone(
    actor: DispatcherActor, payload: ZoneCreate, service: ZoneServiceDep
) -> ZoneRead:
    """Доступ — DISPATCHER.

    Код зоны должен быть уникальным.
    """
    return await service.create_zone(actor, payload)


@router.get(
    "",
    summary="Список зон",
    status_code=200,
    responses=error_responses(401, 403, 503),
    openapi_extra={"x-roles": ["CUSTOMER", "DISPATCHER"]},
)
async def list_zones(
    actor: CustomerOrDispatcherActor, query: Annotated[ZoneQuery, Query()], service: ZoneServiceDep
) -> Page[ZoneRead]:
    """Доступ — CUSTOMER, DISPATCHER.

    Клиент видит только активные зоны.
    """
    return await service.get_zones(actor, query)


@router.get(
    "/{id}",
    summary="Показать зону",
    status_code=200,
    responses=error_responses(401, 403, 404, 503),
    openapi_extra={"x-roles": ["CUSTOMER", "DISPATCHER"]},
)
async def get_zone(
    actor: CustomerOrDispatcherActor, id: EntityId, service: ZoneServiceDep
) -> ZoneRead:
    """Доступ — CUSTOMER, DISPATCHER.

    Клиенту недоступны отключённые зоны.
    """
    return await service.get_zone(actor, id)


@router.put(
    "/{id}",
    summary="Изменить зону",
    status_code=200,
    responses=error_responses(401, 403, 404, 503),
    openapi_extra={"x-roles": ["DISPATCHER"]},
)
async def update_zone(
    actor: DispatcherActor, id: EntityId, payload: ZoneUpdate, service: ZoneServiceDep
) -> ZoneRead:
    """Доступ — DISPATCHER.

    Деактивация закрывает зону для новых заказов.
    """
    return await service.update_zone(actor, id, payload)
