"""JWT bearer declaration for Swagger and typed authorization claims."""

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
    """Represent the account and role resolved for the current request."""

    user_id: int
    role: UserRole


@dataclass(frozen=True, slots=True)
class AccessClaims:
    """Represent verified JWT claims before account lookup."""

    user_id: int
    role: UserRole
    issued_at: datetime
    expires_at: datetime


def ensure_role(actor: Actor, *roles: UserRole) -> Actor:
    """Require one of the operation's allowed roles."""
    if actor.role not in roles:
        raise AccessDenied("This role cannot perform the operation")
    return actor
