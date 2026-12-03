"""Declare actor and RBAC dependencies for protected operations."""

from typing import Annotated

from fastapi import Depends, Request, Security
from fastapi.security import HTTPAuthorizationCredentials

from app.core.config import SettingsDep
from app.core.security import Actor, bearer_scheme

BearerCredentials = Annotated[HTTPAuthorizationCredentials | None, Security(bearer_scheme)]


async def get_current_actor(
    request: Request, credentials: BearerCredentials, settings: SettingsDep
) -> Actor:
    """Resolve a verified JWT to an active account or raise AuthenticationError."""
    raise NotImplementedError


CurrentActor = Annotated[Actor, Depends(get_current_actor)]


async def require_customer(actor: CurrentActor) -> Actor:
    """Require a customer account or raise AccessDenied."""
    raise NotImplementedError


async def require_courier(actor: CurrentActor) -> Actor:
    """Require a courier account or raise AccessDenied."""
    raise NotImplementedError


async def require_dispatcher(actor: CurrentActor) -> Actor:
    """Require a dispatcher account or raise AccessDenied."""
    raise NotImplementedError


async def require_customer_or_dispatcher(actor: CurrentActor) -> Actor:
    """Require a customer or dispatcher account or raise AccessDenied."""
    raise NotImplementedError


CustomerActor = Annotated[Actor, Depends(require_customer)]
CourierActor = Annotated[Actor, Depends(require_courier)]
DispatcherActor = Annotated[Actor, Depends(require_dispatcher)]
CustomerOrDispatcherActor = Annotated[Actor, Depends(require_customer_or_dispatcher)]
