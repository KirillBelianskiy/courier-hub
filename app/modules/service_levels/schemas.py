"""Схемы справочника тарифов."""

from typing import Literal

from app.common.pagination import PageQuery
from app.common.schemas import Code, EntityId, Name, ReadModel, RequestModel, SlaMinutes, WeightKg


class ServiceLevelUpdate(RequestModel):
    """Новое название, условия и состояние активности тарифа."""

    name: Name
    max_weight_kg: WeightKg
    sla_minutes: SlaMinutes
    is_active: bool


class ServiceLevelCreate(ServiceLevelUpdate):
    """Данные для создания тарифа с постоянным кодом."""

    code: Code
    is_active: bool = True


class ServiceLevelRead(ReadModel):
    """Условия тарифа и его состояние в справочнике."""

    id: EntityId
    code: Code
    name: Name
    max_weight_kg: WeightKg
    sla_minutes: SlaMinutes
    is_active: bool


class ServiceLevelQuery(PageQuery):
    """Фильтр тарифов по активности."""

    is_active: bool | None = None
    sort: Literal["id", "code", "name", "sla_minutes"] = "id"
