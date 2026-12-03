"""JWT bearer declaration for Swagger and typed authorization claims."""

from dataclasses import dataclass
from datetime import datetime

from fastapi.security import HTTPBearer

from app.common.enums import UserRole

bearer_scheme = HTTPBearer(
    scheme_name="BearerAuth",
    bearerFormat="JWT",
    description="Supply the access token issued by POST /auth/login.",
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
