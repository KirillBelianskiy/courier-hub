"""HTTP contracts for addresses."""

from typing import Annotated

from fastapi import APIRouter, Query, Response

from app.common.pagination import Page
from app.common.schemas import EntityId
from app.core.dependencies import CustomerActor
from app.core.http import error_responses
from app.modules.addresses.schemas import AddressCreate, AddressQuery, AddressRead, AddressUpdate
from app.modules.dependencies import AddressServiceDep

router = APIRouter(prefix="/addresses", tags=["Addresses"])


@router.post(
    "",
    summary="Добавить адрес",
    status_code=201,
    responses=error_responses(400, 401, 403, 404, 503),
    openapi_extra={"x-roles": ["CUSTOMER"]},
)
async def create_address(
    actor: CustomerActor, payload: AddressCreate, service: AddressServiceDep
) -> AddressRead:
    """Доступ — CUSTOMER.

    Выберите активную зону в GET /zones.
    """
    return await service.create_address(actor, payload)


@router.get(
    "",
    summary="Мои адреса",
    status_code=200,
    responses=error_responses(401, 403, 503),
    openapi_extra={"x-roles": ["CUSTOMER"]},
)
async def list_addresses(
    actor: CustomerActor, query: Annotated[AddressQuery, Query()], service: AddressServiceDep
) -> Page[AddressRead]:
    """Доступ — CUSTOMER.

    Для просмотра старых версий включите include_archived.
    """
    return await service.get_addresses(actor, query)


@router.get(
    "/{id}",
    summary="Показать версию адреса",
    status_code=200,
    responses=error_responses(401, 403, 404, 503),
    openapi_extra={"x-roles": ["CUSTOMER"]},
)
async def get_address(
    actor: CustomerActor, id: EntityId, service: AddressServiceDep
) -> AddressRead:
    """Доступ — CUSTOMER.

    Доступна только владельцу.
    """
    return await service.get_address(actor, id)


@router.post(
    "/{id}/replace",
    summary="Заменить адрес",
    status_code=201,
    responses=error_responses(400, 401, 403, 404, 409, 503),
    openapi_extra={"x-roles": ["CUSTOMER"]},
)
async def update_address(
    actor: CustomerActor, id: EntityId, payload: AddressUpdate, service: AddressServiceDep
) -> AddressRead:
    """Доступ — CUSTOMER.

    Старая версия архивируется. Используйте новый ID в следующих заказах.
    """
    return await service.update_address(actor, id, payload)


@router.delete(
    "/{id}",
    summary="Архивировать адрес",
    status_code=204,
    response_class=Response,
    responses=error_responses(401, 403, 404, 503),
    openapi_extra={"x-roles": ["CUSTOMER"]},
)
async def delete_address(actor: CustomerActor, id: EntityId, service: AddressServiceDep) -> None:
    """Доступ — CUSTOMER.

    Связанные заказы сохраняют ссылку на эту версию.
    """
    return await service.delete_address(actor, id)
