"""Customer address book DTOs."""

from typing import Annotated, Literal

from pydantic import AwareDatetime, StringConstraints

from app.common.pagination import PageQuery
from app.common.schemas import EntityId, ReadModel, RequestModel

Street = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
AddressPart = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=30)]
Label = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]


class AddressFields(RequestModel):
    """Describe an address and its assigned city zone."""

    zone_id: EntityId
    street: Street
    building: AddressPart
    unit: AddressPart | None = None
    label: Label | None = None


class AddressCreate(AddressFields):
    """Create an address in the customer's address book."""


class AddressUpdate(AddressFields):
    """Replace an address revision with new values."""


class AddressRead(ReadModel):
    """Expose an address revision and its archive timestamp."""

    id: EntityId
    customer_id: EntityId
    zone_id: EntityId
    street: str
    building: str
    unit: str | None
    label: str | None
    created_at: AwareDatetime
    archived_at: AwareDatetime | None


class AddressQuery(PageQuery):
    """Filter current or archived revisions by owner-scoped attributes."""

    zone_id: EntityId | None = None
    include_archived: bool = False
    sort: Literal["id", "created_at", "street"] = "id"
