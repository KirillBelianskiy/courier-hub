"""Схемы профилей и доступности курьеров."""

from typing import Literal

from app.common.pagination import PageQuery
from app.common.schemas import EntityId, Name, ReadModel, RequestModel
from app.modules.auth.schemas import AccountCredentials
from app.modules.users.schemas import UserRead
from app.modules.zones.schemas import ZoneRead


class CourierCreate(AccountCredentials):
    """Данные для создания учётной записи, профиля курьера и его зон."""

    zone_ids: list[EntityId]


class CourierUpdate(RequestModel):
    """Новое отображаемое имя курьера."""

    full_name: Name


class AvailabilityUpdate(RequestModel):
    """Признак готовности курьера принимать новые назначения."""

    is_available: bool


class CourierRead(ReadModel):
    """Профиль курьера с учётной записью и зонами обслуживания."""

    user_id: EntityId
    user: UserRead
    is_available: bool
    zones: list[ZoneRead]


class CourierQuery(PageQuery):
    """Фильтры и параметры сортировки профилей курьеров."""

    zone_id: EntityId | None = None
    is_available: bool | None = None
    is_active: bool | None = None
    sort: Literal["user_id", "full_name"] = "user_id"


class AvailableCourierQuery(PageQuery):
    """Фильтры свободных и готовых к работе курьеров с учётом заказа."""

    order_id: EntityId | None = None
    sort: Literal["user_id", "full_name"] = "user_id"
