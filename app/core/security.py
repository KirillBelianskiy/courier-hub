"""Схема Bearer для Swagger и типы данных авторизации."""

from dataclasses import dataclass
from datetime import datetime

from fastapi.security import HTTPBearer

from app.common.enums import UserRole
from app.core.exceptions import AccessDenied

bearer_scheme = HTTPBearer(
    scheme_name="BearerAuth",
    bearerFormat="JWT",
    description="Вставьте access_token из POST /auth/login без префикса Bearer.",
    auto_error=False,
)
JWT_ALGORITHM = "HS256"


@dataclass(frozen=True, slots=True)
class Actor:
    """Учётная запись и роль пользователя текущего запроса."""

    user_id: int
    role: UserRole


@dataclass(frozen=True, slots=True)
class AccessClaims:
    """Поля проверенного JWT до поиска учётной записи."""

    user_id: int
    role: UserRole
    issued_at: datetime
    expires_at: datetime


def ensure_role(actor: Actor, *roles: UserRole) -> Actor:
    """Проверяет, что роль пользователя разрешена для операции."""
    if actor.role not in roles:
        raise AccessDenied("This role cannot perform the operation")
    return actor
