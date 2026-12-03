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
    status_code=201,
    responses=error_responses(400, 401, 403, 404, 503),
    openapi_extra={"x-roles": ["CUSTOMER"]},
)
async def create_address(
    actor: CustomerActor, payload: AddressCreate, service: AddressServiceDep
) -> AddressRead:
    """Create a customer address revision in an active zone."""
    raise NotImplementedError


@router.get(
    "",
    status_code=200,
    responses=error_responses(401, 403, 503),
    openapi_extra={"x-roles": ["CUSTOMER"]},
)
async def list_addresses(
    actor: CustomerActor, query: Annotated[AddressQuery, Query()], service: AddressServiceDep
) -> Page[AddressRead]:
    """List the customer's address book."""
    raise NotImplementedError


@router.get(
    "/{id}",
    status_code=200,
    responses=error_responses(401, 403, 404, 503),
    openapi_extra={"x-roles": ["CUSTOMER"]},
)
async def get_address(
    actor: CustomerActor, id: EntityId, service: AddressServiceDep
) -> AddressRead:
    """Read an owned address revision."""
    raise NotImplementedError


@router.post(
    "/{id}/replace",
    status_code=201,
    responses=error_responses(400, 401, 403, 404, 409, 503),
    openapi_extra={"x-roles": ["CUSTOMER"]},
)
async def update_address(
    actor: CustomerActor, id: EntityId, payload: AddressUpdate, service: AddressServiceDep
) -> AddressRead:
    """Archive the current address and return the replacement revision."""
    raise NotImplementedError


@router.delete(
    "/{id}",
    status_code=204,
    response_class=Response,
    responses=error_responses(401, 403, 404, 503),
    openapi_extra={"x-roles": ["CUSTOMER"]},
)
async def delete_address(actor: CustomerActor, id: EntityId, service: AddressServiceDep) -> None:
    """Archive the owned address while retaining order history."""
    raise NotImplementedError
