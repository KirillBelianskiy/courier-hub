"""Service zone DTOs."""

from typing import Literal

from app.common.pagination import PageQuery
from app.common.schemas import Code, EntityId, Name, ReadModel, RequestModel


class ZoneUpdate(RequestModel):
    """Replace editable zone attributes."""

    name: Name
    is_active: bool


class ZoneCreate(ZoneUpdate):
    """Create a zone with a stable business code."""

    code: Code
    is_active: bool = True


class ZoneRead(ReadModel):
    """Expose the identity, label and activation state of a zone."""

    id: EntityId
    code: Code
    name: Name
    is_active: bool


class ZoneQuery(PageQuery):
    """Filter zones by their activation status."""

    is_active: bool | None = None
    sort: Literal["id", "code", "name"] = "id"
