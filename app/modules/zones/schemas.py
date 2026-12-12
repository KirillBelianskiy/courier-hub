"""Схемы справочника зон."""

from typing import Literal

from app.common.pagination import PageQuery
from app.common.schemas import Code, EntityId, Name, ReadModel, RequestModel


class ZoneUpdate(RequestModel):
    """Новые значения редактируемых полей зоны."""

    name: Name
    is_active: bool


class ZoneCreate(ZoneUpdate):
    """Данные для создания зоны с постоянным кодом."""

    code: Code
    is_active: bool = True


class ZoneRead(ReadModel):
    """Идентификатор, название и состояние активности зоны."""

    id: EntityId
    code: Code
    name: Name
    is_active: bool


class ZoneQuery(PageQuery):
    """Фильтр зон по активности."""

    is_active: bool | None = None
    sort: Literal["id", "code", "name"] = "id"
