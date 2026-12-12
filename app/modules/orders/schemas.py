"""Order composition, lifecycle history and collection DTOs."""

from typing import Annotated, Literal

from pydantic import AliasChoices, AliasPath, AwareDatetime, ConfigDict, Field, StringConstraints

from app.common.enums import OrderStatus
from app.common.pagination import PageQuery
from app.common.schemas import EntityId, Name, ReadModel, RequestModel, WeightKg
from app.modules.addresses.schemas import AddressRead


class ParcelWrite(RequestModel):
    """Describe one parcel in ordered request composition."""

    description: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=250)
    ]
    weight_kg: WeightKg


class ParcelRead(ReadModel):
    """Expose a persisted parcel and its position within its order."""

    id: EntityId
    position: int
    description: str
    weight_kg: WeightKg


class OrderUpdate(RequestModel):
    """Replace the service level and complete parcel list of an unassigned new order."""

    service_level_id: EntityId
    parcels: Annotated[list[ParcelWrite], Field(min_length=1)]


class OrderCreate(OrderUpdate):
    """Create an order with its full parcel list and two owned address revisions."""

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "pickup_address_id": 1,
                    "dropoff_address_id": 18,
                    "service_level_id": 2,
                    "recipient_name": "Анна Иванова",
                    "recipient_phone": "+79990000000",
                    "parcels": [
                        {"description": "Книги", "weight_kg": "1.2"},
                        {"description": "Письмо", "weight_kg": "0.05"},
                    ],
                }
            ]
        }
    )

    pickup_address_id: EntityId
    dropoff_address_id: EntityId
    recipient_name: Name
    recipient_phone: Annotated[str, StringConstraints(pattern=r"^[+]?[0-9]{7,15}$")]


class OrderSummary(ReadModel):
    """Expose the lifecycle state and key references of an order."""

    id: EntityId
    customer_id: EntityId = Field(
        validation_alias=AliasChoices("customer_id", AliasPath("pickup_address", "customer_id")),
    )
    pickup_address_id: EntityId
    dropoff_address_id: EntityId
    service_level_id: EntityId
    status: OrderStatus
    created_at: AwareDatetime
    due_at: AwareDatetime


class OrderRead(OrderSummary):
    """Expose order details including historical address revisions and parcel composition."""

    recipient_name: Name
    recipient_phone: str
    pickup_address: AddressRead
    dropoff_address: AddressRead
    parcels: list[ParcelRead]


class OrderStatusRead(ReadModel):
    """Expose a single recorded order status change."""

    id: EntityId
    order_id: EntityId
    actor_id: EntityId | None
    previous_status: OrderStatus | None
    new_status: OrderStatus
    changed_at: AwareDatetime


class OrderQuery(PageQuery):
    """Filter orders visible to an actor by status, zone or service level."""

    status: OrderStatus | None = None
    destination_zone_id: EntityId | None = None
    service_level_id: EntityId | None = None
    sort: Literal["id", "created_at", "due_at"] = "created_at"
