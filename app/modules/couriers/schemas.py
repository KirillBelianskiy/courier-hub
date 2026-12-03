"""Courier profiles and work availability DTOs."""

from typing import Literal

from app.common.pagination import PageQuery
from app.common.schemas import EntityId, Name, ReadModel, RequestModel
from app.modules.auth.schemas import AccountCredentials
from app.modules.users.schemas import UserRead
from app.modules.zones.schemas import ZoneRead


class CourierCreate(AccountCredentials):
    """Create an account and courier profile in the same transaction."""

    zone_ids: list[EntityId]


class CourierUpdate(RequestModel):
    """Update the courier's display name."""

    full_name: Name


class AvailabilityUpdate(RequestModel):
    """Set whether the courier accepts new assignments."""

    is_available: bool


class CourierRead(ReadModel):
    """Expose the profile together with its account and service zones."""

    user_id: EntityId
    user: UserRead
    is_available: bool
    zones: list[ZoneRead]


class CourierQuery(PageQuery):
    """Filter and sort courier profiles and their memberships."""

    zone_id: EntityId | None = None
    is_available: bool | None = None
    is_active: bool | None = None
    sort: Literal["user_id", "full_name"] = "user_id"


class AvailableCourierQuery(PageQuery):
    """List active, willing, unoccupied couriers for an optional order."""

    order_id: EntityId | None = None
    sort: Literal["user_id", "full_name"] = "user_id"
