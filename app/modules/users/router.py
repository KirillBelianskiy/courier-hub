"""HTTP contracts for users."""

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
    status_code=200,
    responses=error_responses(401, 503),
    openapi_extra={"x-roles": ["CUSTOMER", "COURIER", "DISPATCHER"]},
)
async def get_own_user(actor: CurrentActor, service: UserServiceDep) -> UserRead:
    """Read the authenticated account profile."""
    return await service.get_user(actor, actor.user_id)


@router.put(
    "/me",
    status_code=200,
    responses=error_responses(401, 503),
    openapi_extra={"x-roles": ["CUSTOMER", "COURIER", "DISPATCHER"]},
)
async def update_own_user(
    actor: CurrentActor, payload: UserUpdate, service: UserServiceDep
) -> UserRead:
    """Update the authenticated account's display name."""
    return await service.update_user(actor, payload)


@router.get(
    "",
    status_code=200,
    responses=error_responses(401, 403, 503),
    openapi_extra={"x-roles": ["DISPATCHER"]},
)
async def list_users(
    actor: DispatcherActor, query: Annotated[UserQuery, Query()], service: UserServiceDep
) -> Page[UserRead]:
    """List accounts by role and activation status."""
    return await service.get_users(actor, query)


@router.get(
    "/{id}",
    status_code=200,
    responses=error_responses(401, 403, 404, 503),
    openapi_extra={"x-roles": ["DISPATCHER"]},
)
async def get_user(actor: DispatcherActor, id: EntityId, service: UserServiceDep) -> UserRead:
    """Read an account by identifier."""
    return await service.get_user(actor, id)


@router.post(
    "/{id}/deactivate",
    status_code=200,
    responses=error_responses(401, 403, 404, 409, 503),
    openapi_extra={"x-roles": ["DISPATCHER"]},
)
async def deactivate_user(
    actor: DispatcherActor, id: EntityId, service: UserServiceDep
) -> UserRead:
    """Deactivate the account when it has no active courier work."""
    return await service.deactivate_user(actor, id)
