"""HTTP-маршруты регистрации и входа."""

from fastapi import APIRouter

from app.core.http import error_responses
from app.modules.auth.schemas import AccessToken, CustomerRegistration, LoginRequest
from app.modules.dependencies import AuthServiceDep
from app.modules.users.schemas import UserRead

router = APIRouter(prefix="/auth", tags=["Auth"])


@router.post(
    "/register",
    summary="Регистрация клиента",
    status_code=201,
    responses=error_responses(409, 503),
    openapi_extra={"x-roles": []},
)
async def register(payload: CustomerRegistration, service: AuthServiceDep) -> UserRead:
    """Доступ — без авторизации.

    Поле role запрещено. Новый пользователь получает роль CUSTOMER.
    """
    return await service.register(payload)


@router.post(
    "/login",
    summary="Получить JWT",
    status_code=200,
    responses=error_responses(401, 503),
    openapi_extra={"x-roles": []},
)
async def login(payload: LoginRequest, service: AuthServiceDep) -> AccessToken:
    """Доступ — без авторизации.

    Скопируйте access_token в Authorize без префикса Bearer.
    """
    return await service.authenticate(payload)
