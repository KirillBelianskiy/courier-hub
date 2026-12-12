"""HTTP-маршруты управления курьерами."""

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
    summary="Создать курьера",
    status_code=201,
    responses=error_responses(400, 401, 403, 404, 409, 503),
    openapi_extra={"x-roles": ["DISPATCHER"]},
)
async def create_courier(
    actor: DispatcherActor, payload: CourierCreate, service: CourierServiceDep
) -> CourierRead:
    """Доступ — DISPATCHER.

    Аккаунт, профиль и зоны создаются в одной транзакции.
    """
    return await service.create_courier(actor, payload)


@router.get(
    "",
    summary="Профили курьеров",
    status_code=200,
    responses=error_responses(401, 403, 503),
    openapi_extra={"x-roles": ["DISPATCHER"]},
)
async def list_couriers(
    actor: DispatcherActor, query: Annotated[CourierQuery, Query()], service: CourierServiceDep
) -> Page[CourierRead]:
    """Доступ — DISPATCHER.

    Доступность означает готовность брать новые заказы.
    """
    return await service.get_couriers(actor, query)


@router.get(
    "/available",
    summary="Подобрать свободного курьера",
    status_code=200,
    responses=error_responses(401, 403, 404, 503),
    openapi_extra={"x-roles": ["DISPATCHER"]},
)
async def list_available_couriers(
    actor: DispatcherActor,
    query: Annotated[AvailableCourierQuery, Query()],
    service: CourierServiceDep,
) -> Page[CourierRead]:
    """Доступ — DISPATCHER.

    Передайте order_id для проверки обеих зон маршрута.
    """
    return await service.get_available_couriers(actor, query)


@router.get(
    "/{id}",
    summary="Профиль курьера",
    status_code=200,
    responses=error_responses(401, 403, 404, 503),
    openapi_extra={"x-roles": ["DISPATCHER"]},
)
async def get_courier(
    actor: DispatcherActor, id: EntityId, service: CourierServiceDep
) -> CourierRead:
    """Доступ — DISPATCHER.

    Включает учётную запись и обслуживаемые зоны.
    """
    return await service.get_courier(actor, id)


@router.put(
    "/{id}",
    summary="Изменить имя курьера",
    status_code=200,
    responses=error_responses(401, 403, 404, 503),
    openapi_extra={"x-roles": ["DISPATCHER"]},
)
async def update_courier(
    actor: DispatcherActor, id: EntityId, payload: CourierUpdate, service: CourierServiceDep
) -> CourierRead:
    """Доступ — DISPATCHER.

    Используйте идентификатор user_id из списка профилей.
    """
    return await service.update_courier(actor, id, payload)


@router.put(
    "/{id}/availability",
    summary="Изменить доступность",
    status_code=200,
    responses=error_responses(401, 403, 404, 503),
    openapi_extra={"x-roles": ["DISPATCHER"]},
)
async def set_availability(
    actor: DispatcherActor, id: EntityId, payload: AvailabilityUpdate, service: CourierServiceDep
) -> CourierRead:
    """Доступ — DISPATCHER.

    Текущая доставка сохраняется.
    """
    return await service.set_availability(actor, id, is_available=payload.is_available)


@router.put(
    "/{id}/zones/{zone_id}",
    summary="Добавить зону курьеру",
    status_code=200,
    responses=error_responses(400, 401, 403, 404, 503),
    openapi_extra={"x-roles": ["DISPATCHER"]},
)
async def assign_zone(
    actor: DispatcherActor, id: EntityId, zone_id: EntityId, service: CourierServiceDep
) -> CourierRead:
    """Доступ — DISPATCHER.

    Повторное добавление активной зоны безопасно.
    """
    return await service.assign_zone(actor, id, zone_id)


@router.delete(
    "/{id}/zones/{zone_id}",
    summary="Снять зону обслуживания",
    status_code=204,
    response_class=Response,
    responses=error_responses(401, 403, 404, 409, 503),
    openapi_extra={"x-roles": ["DISPATCHER"]},
)
async def remove_zone(
    actor: DispatcherActor, id: EntityId, zone_id: EntityId, service: CourierServiceDep
) -> None:
    """Доступ — DISPATCHER.

    Зона действующего заказа защищена до закрытия назначения.
    """
    return await service.remove_zone(actor, id, zone_id)
