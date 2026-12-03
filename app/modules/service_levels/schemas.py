"""Service level catalog DTOs."""

from typing import Literal

from app.common.pagination import PageQuery
from app.common.schemas import Code, EntityId, Name, ReadModel, RequestModel, SlaMinutes, WeightKg


class ServiceLevelUpdate(RequestModel):
    """Replace the display name, terms and activation state of a service level."""

    name: Name
    max_weight_kg: WeightKg
    sla_minutes: SlaMinutes
    is_active: bool


class ServiceLevelCreate(ServiceLevelUpdate):
    """Create a service level with a stable business code."""

    code: Code
    is_active: bool = True


class ServiceLevelRead(ReadModel):
    """Expose service level terms and catalog state."""

    id: EntityId
    code: Code
    name: Name
    max_weight_kg: WeightKg
    sla_minutes: SlaMinutes
    is_active: bool


class ServiceLevelQuery(PageQuery):
    """Filter service levels by activation state."""

    is_active: bool | None = None
    sort: Literal["id", "code", "name", "sla_minutes"] = "id"
