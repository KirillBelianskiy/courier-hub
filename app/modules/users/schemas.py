"""Схемы профилей и управления пользователями."""

from typing import Literal

from pydantic import AwareDatetime, EmailStr

from app.common.enums import UserRole
from app.common.pagination import PageQuery
from app.common.schemas import EntityId, Name, ReadModel, RequestModel


class UserUpdate(RequestModel):
    """Новое отображаемое имя текущего пользователя."""

    full_name: Name


class UserRead(ReadModel):
    """Публичные данные учётной записи без хеша пароля."""

    id: EntityId
    email: EmailStr
    full_name: Name
    role: UserRole
    is_active: bool
    created_at: AwareDatetime


class UserQuery(PageQuery):
    """Фильтры пользователей по роли и активности."""

    role: UserRole | None = None
    is_active: bool | None = None
    sort: Literal["id", "email", "created_at"] = "id"
