"""User administration and profile DTOs."""

from typing import Literal

from pydantic import AwareDatetime, EmailStr

from app.common.enums import UserRole
from app.common.pagination import PageQuery
from app.common.schemas import EntityId, Name, ReadModel, RequestModel


class UserUpdate(RequestModel):
    """Update the display name of the current account."""

    full_name: Name


class UserRead(ReadModel):
    """Expose public account attributes without the password hash."""

    id: EntityId
    email: EmailStr
    full_name: Name
    role: UserRole
    is_active: bool
    created_at: AwareDatetime


class UserQuery(PageQuery):
    """Filter users by role or activation status."""

    role: UserRole | None = None
    is_active: bool | None = None
    sort: Literal["id", "email", "created_at"] = "id"
