"""Test-only control data and operations reused by lifecycle checks."""

from datetime import UTC, datetime, timedelta
from decimal import Decimal
from typing import Any

from httpx import AsyncClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

DEMO_PASSWORD = "tests-only-password"


def order_payload() -> dict[str, Any]:
    """Return a fresh valid request for the fixture route."""
    return {
        "pickup_address_id": 101,
        "dropoff_address_id": 102,
        "service_level_id": 101,
        "recipient_name": "Test Receiver",
        "recipient_phone": "+79995556677",
        "parcels": [
            {"description": "Books", "weight_kg": "1.200"},
            {"description": "Documents", "weight_kg": "0.300"},
        ],
    }


async def login(client: AsyncClient, account: str) -> dict[str, str]:
    """Authenticate a fixture account using its known credentials."""
    response = await client.post(
        "/auth/login",
        json={
            "email": f"{account}@example.com",
            "password": DEMO_PASSWORD,
        },
    )
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


async def new_order(client: AsyncClient, *, account: str = "customer") -> int:
    """Create an order through the HTTP API."""
    response = await client.post(
        "/orders", headers=await login(client, account), json=order_payload()
    )
    assert response.status_code == 201, response.text
    return int(response.json()["id"])


async def assign_order(client: AsyncClient, order_id: int, courier_id: int = 201) -> int:
    """Dispatch through the HTTP command and return the assignment ID."""
    response = await client.post(
        f"/dispatch/orders/{order_id}/assign",
        headers=await login(client, "dispatcher"),
        json={"courier_id": courier_id},
    )
    assert response.status_code == 201, response.text
    return int(response.json()["id"])


async def insert_order(
    session: AsyncSession,
    *,
    due_at: datetime | None = None,
    parcels: bool = True,
    dropoff_id: int = 102,
    weight: str = "1.250",
) -> int:
    """Stage a new fixture order and optionally its initial composition."""
    due_at = due_at or datetime.now(UTC) + timedelta(hours=1)
    result = await session.execute(
        text("""
        INSERT INTO courier.delivery_orders(
            pickup_address_id, dropoff_address_id, service_level_id,
            recipient_name, recipient_phone, created_at, due_at
        ) VALUES (101, :dropoff_id, 101, 'Test Receiver', '+79995556677', :created_at, :due_at)
        RETURNING id
    """),
        {
            "dropoff_id": dropoff_id,
            "created_at": due_at - timedelta(hours=1),
            "due_at": due_at,
        },
    )
    order_id = int(result.scalar_one())
    if parcels:
        await session.execute(
            text("""
            INSERT INTO courier.parcels(order_id, position, description, weight_kg)
            VALUES (:id, 1, 'Books', CAST(:weight AS numeric))
        """),
            {"id": order_id, "weight": Decimal(weight)},
        )
    return order_id


async def assignment(
    session: AsyncSession,
    order_id: int,
    courier: int = 201,
    dispatcher: int = 301,
) -> int:
    """Call the same database function used by the assignment endpoint."""
    result = await session.execute(
        text("SELECT courier.assign_courier(:o, :c, :d)"),
        {"o": order_id, "c": courier, "d": dispatcher},
    )
    return int(result.scalar_one())
