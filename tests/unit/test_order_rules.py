"""Validate HTTP input and the order state relationships."""

from copy import deepcopy

import pytest
from pydantic import ValidationError
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.deliveries.schemas import DeliveryFailure
from app.modules.orders.schemas import OrderCreate
from tests.sample import assignment, insert_order, order_payload


def test_require_parcels() -> None:
    """Reject an empty parcel composition at the request boundary."""
    data = order_payload()
    data["parcels"] = []
    with pytest.raises(ValidationError, match="parcels"):
        OrderCreate.model_validate(data)


@pytest.mark.asyncio
async def test_reject_overweight_order(
    db_session: AsyncSession, operators: dict[str, int]
) -> None:
    """Enforce the exact decimal limit and reject excess weight at commit."""
    async with db_session.begin():
        await insert_order(db_session, weight="10.000")
    with pytest.raises(DBAPIError, match="composition"):
        async with db_session.begin():
            await insert_order(db_session, weight="10.001")


@pytest.mark.asyncio
async def test_allowed_status_transitions(
    db_session: AsyncSession, operators: dict[str, int]
) -> None:
    """Accept the complete happy-path state progression and record each event."""
    async with db_session.begin():
        order_id = await insert_order(db_session)
        await assignment(db_session, order_id)
        await db_session.execute(text("SELECT courier.confirm_pickup(:id, 201)"), {"id": order_id})
        await db_session.execute(
            text("SELECT courier.complete_delivery(:id, 201, 'DELIVERED', NULL)"), {"id": order_id}
        )
    rows = await db_session.scalars(
        text(
            "SELECT new_status FROM courier.order_status_history WHERE order_id = :id ORDER BY id"
        ),
        {"id": order_id},
    )
    assert list(rows) == ["CREATED", "ASSIGNED", "IN_TRANSIT", "DELIVERED"]


@pytest.mark.asyncio
async def test_terminal_status_is_immutable(
    db_session: AsyncSession, operators: dict[str, int]
) -> None:
    """Reject a direct transition out of a terminal state."""
    async with db_session.begin():
        order_id = await insert_order(db_session)
        await db_session.execute(text("SELECT courier.cancel_order(:id, 101)"), {"id": order_id})
    with pytest.raises(DBAPIError, match="transition"):
        async with db_session.begin():
            await db_session.execute(
                text("UPDATE courier.delivery_orders SET status = 'CREATED' WHERE id = :id"),
                {"id": order_id},
            )


def test_reject_failure_without_return() -> None:
    """Require return confirmation and a nonblank reason for a failed delivery."""
    for invalid in (
        {"returned_to_sender": False, "failure_reason": "Refused"},
        {"returned_to_sender": True, "failure_reason": " "},
        {"failure_reason": "Refused"},
    ):
        with pytest.raises(ValidationError):
            DeliveryFailure.model_validate(invalid)


@pytest.mark.parametrize("weight", ["0", "-1", "NaN", "0.0001"])
def test_invalid_parcel_weight(weight: str) -> None:
    """Reject zero, negative, nonfinite and over-precision weights."""
    data = deepcopy(order_payload())
    data["parcels"][0]["weight_kg"] = weight
    with pytest.raises(ValidationError, match="weight_kg"):
        OrderCreate.model_validate(data)


@pytest.mark.parametrize("confirmation", [1, 1.0, "true"])
def test_return_requires_json_true(confirmation: object) -> None:
    """Reject values that compare equal to True without being an explicit confirmation."""
    with pytest.raises(ValidationError, match="returned_to_sender"):
        DeliveryFailure.model_validate(
            {"returned_to_sender": confirmation, "failure_reason": "Absent"}
        )
    assert DeliveryFailure(returned_to_sender=True, failure_reason="Absent").returned_to_sender


def test_boolean_is_not_a_resource_identifier() -> None:
    """Do not silently assign a courier or select an address with ID one."""
    from app.modules.assignments.schemas import AssignCourier
    from app.modules.couriers.schemas import CourierCreate
    from tests.sample import DEMO_PASSWORD

    with pytest.raises(ValidationError, match="courier_id"):
        AssignCourier.model_validate({"courier_id": True})
    with pytest.raises(ValidationError, match="pickup_address_id"):
        OrderCreate.model_validate(order_payload() | {"pickup_address_id": True})
    with pytest.raises(ValidationError, match="zone_ids"):
        CourierCreate.model_validate(
            {
                "email": "new@example.com",
                "full_name": "Courier",
                "password": DEMO_PASSWORD,
                "zone_ids": [True],
            }
        )
