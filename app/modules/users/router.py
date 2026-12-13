"""HTTP-маршруты управления пользователями."""

from typing import Annotated

from fastapi import APIRouter, Query

from app.common.pagination import Page
from app.common.schemas import EntityId
from app.core.dependencies import CurrentActor, DispatcherActor
from app.core.http import error_responses
from app.modules.dependencies import UserServiceDep
from app.modules.users.schemas import UserQuery, UserRead, UserUpdate

router = APIRouter(prefix="/users", tags=["Users"])


@router.get(
    "/me",
    summary="Мой профиль",
    status_code=200,
    responses=error_responses(401, 503),
    openapi_extra={"x-roles": ["CUSTOMER", "COURIER", "DISPATCHER"]},
)
async def get_own_user(actor: CurrentActor, service: UserServiceDep) -> UserRead:
    """Доступ — CUSTOMER, COURIER, DISPATCHER.

    Показывает ID и роль для текущего токена.
    """
    return await service.get_user(actor, actor.user_id)


@router.put(
    "/me",
    summary="Изменить моё имя",
    status_code=200,
    responses=error_responses(401, 503),
    openapi_extra={"x-roles": ["CUSTOMER", "COURIER", "DISPATCHER"]},
)
async def update_own_user(
    actor: CurrentActor, payload: UserUpdate, service: UserServiceDep
) -> UserRead:
    """Доступ — CUSTOMER, COURIER, DISPATCHER.

    Меняет только отображаемое имя.
    """
    return await service.update_user(actor, payload)


@router.get(
    "",
    summary="Список пользователей",
    status_code=200,
    responses=error_responses(401, 403, 503),
    openapi_extra={"x-roles": ["DISPATCHER"]},
)
async def list_users(
    actor: DispatcherActor, query: Annotated[UserQuery, Query()], service: UserServiceDep
) -> Page[UserRead]:
    """Доступ — DISPATCHER.

    Фильтры по роли и активности можно сочетать.
    """
    return await service.get_users(actor, query)


@router.get(
    "/{id}",
    summary="Профиль пользователя",
    status_code=200,
    responses=error_responses(401, 403, 404, 503),
    openapi_extra={"x-roles": ["DISPATCHER"]},
)
async def get_user(actor: DispatcherActor, id: EntityId, service: UserServiceDep) -> UserRead:
    """Доступ — DISPATCHER.

    Возвращает данные выбранной учётной записи.
    """
    return await service.get_user(actor, id)


@router.post(
    "/{id}/deactivate",
    summary="Деактивировать аккаунт",
    status_code=200,
    responses=error_responses(401, 403, 404, 409, 503),
    openapi_extra={"x-roles": ["DISPATCHER"]},
)
async def deactivate_user(
    actor: DispatcherActor, id: EntityId, service: UserServiceDep
) -> UserRead:
    """Доступ — DISPATCHER.

    Занятого курьера и диспетчера отключить нельзя.
    """
    return await service.deactivate_user(actor, id)
