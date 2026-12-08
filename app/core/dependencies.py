"""Declare actor and RBAC dependencies for protected operations."""

from typing import Annotated

from fastapi import Depends, Request, Security
from fastapi.security import HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.common.enums import UserRole
from app.core.config import SettingsDep
from app.core.exceptions import AuthenticationError, DatabaseUnavailable
from app.core.security import Actor, bearer_scheme, ensure_role
from app.modules.auth.service import AuthService
from app.modules.users.repository import UserRepository

BearerCredentials = Annotated[HTTPAuthorizationCredentials | None, Security(bearer_scheme)]


async def get_current_actor(
    request: Request, credentials: BearerCredentials, settings: SettingsDep
) -> Actor:
    """Resolve a verified JWT to an active account or raise AuthenticationError."""
    if credentials is None:
        raise AuthenticationError("A bearer token is required")
    factory: async_sessionmaker[AsyncSession] | None = getattr(
        request.app.state, "session_factory", None
    )
    if factory is None:
        raise DatabaseUnavailable("Database connection is not configured")
    async with factory() as session:
        users = UserRepository(session)
        claims = AuthService(session, users, settings).verify_access_token(credentials.credentials)
        user = await users.get(claims.user_id)
        if user is None or not user.is_active or user.role != claims.role:
            raise AuthenticationError("The account is inactive or the token is outdated")
        return Actor(user.id, user.role)


CurrentActor = Annotated[Actor, Depends(get_current_actor)]


async def require_customer(actor: CurrentActor) -> Actor:
    """Require a customer account or raise AccessDenied."""
    return ensure_role(actor, UserRole.CUSTOMER)


async def require_courier(actor: CurrentActor) -> Actor:
    """Require a courier account or raise AccessDenied."""
    return ensure_role(actor, UserRole.COURIER)


async def require_dispatcher(actor: CurrentActor) -> Actor:
    """Require a dispatcher account or raise AccessDenied."""
    return ensure_role(actor, UserRole.DISPATCHER)


async def require_customer_or_dispatcher(actor: CurrentActor) -> Actor:
    """Require a customer or dispatcher account or raise AccessDenied."""
    return ensure_role(actor, UserRole.CUSTOMER, UserRole.DISPATCHER)


CustomerActor = Annotated[Actor, Depends(require_customer)]
CourierActor = Annotated[Actor, Depends(require_courier)]
DispatcherActor = Annotated[Actor, Depends(require_dispatcher)]
CustomerOrDispatcherActor = Annotated[Actor, Depends(require_customer_or_dispatcher)]
