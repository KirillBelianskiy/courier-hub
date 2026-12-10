"""HTTP contracts for auth."""

from fastapi import APIRouter

from app.core.http import error_responses
from app.modules.auth.schemas import AccessToken, CustomerRegistration, LoginRequest
from app.modules.dependencies import AuthServiceDep
from app.modules.users.schemas import UserRead

router = APIRouter(prefix="/auth", tags=["Auth"])


@router.post(
    "/register",
    status_code=201,
    responses=error_responses(409, 503),
    openapi_extra={"x-roles": []},
)
async def register(payload: CustomerRegistration, service: AuthServiceDep) -> UserRead:
    """Register a new customer account."""
    return await service.register(payload)


@router.post(
    "/login",
    status_code=200,
    responses=error_responses(401, 503),
    openapi_extra={"x-roles": []},
)
async def login(payload: LoginRequest, service: AuthServiceDep) -> AccessToken:
    """Authenticate an active account and issue a bearer token."""
    return await service.authenticate(payload)
