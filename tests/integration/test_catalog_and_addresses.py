"""Test catalog mutations and immutable customer address revisions."""

import pytest
from httpx import AsyncClient

from tests.sample import DEMO_PASSWORD, login, new_order


@pytest.mark.asyncio
async def test_catalog_crud(api_client: AsyncClient, operators: dict[str, int]) -> None:
    """Create, read, update and list catalog entries through the dispatcher API."""
    headers = await login(api_client, "dispatcher")
    zone = await api_client.post("/zones", headers=headers, json={"code": "c", "name": "East"})
    assert zone.status_code == 201, zone.text
    zone_path = f"/zones/{zone.json()['id']}"
    assert (await api_client.get(zone_path, headers=headers)).json()["name"] == "East"
    modified = await api_client.put(
        zone_path, headers=headers, json={"name": "East district", "is_active": False}
    )
    assert modified.status_code == 200 and modified.json()["is_active"] is False
    result = await api_client.get(
        "/zones", headers=headers, params={"is_active": "false", "sort": "name", "limit": 1}
    )
    assert result.json()["total"] == 1
    level = await api_client.post(
        "/service-levels",
        headers=headers,
        json={
            "code": "express",
            "name": "Express",
            "max_weight_kg": "2",
            "sla_minutes": 20,
        },
    )
    assert level.status_code == 201, level.text
    listing = await api_client.get(
        "/service-levels", headers=headers, params={"sort": "sla_minutes", "limit": 1}
    )
    assert listing.json()["items"][0]["code"] == "express"


@pytest.mark.asyncio
async def test_customer_address_lifecycle(
    api_client: AsyncClient, operators: dict[str, int]
) -> None:
    """Create, modify, archive and filter customer addresses."""
    headers = await login(api_client, "customer")
    payload = {"zone_id": 1, "street": "Test Way", "building": "39"}
    address = await api_client.post("/addresses", headers=headers, json=payload)
    assert address.status_code == 201, address.text
    first = address.json()["id"]
    replacement = await api_client.post(
        f"/addresses/{first}/replace", headers=headers, json=payload | {"building": "49"}
    )
    assert replacement.status_code == 201, replacement.text
    second = replacement.json()["id"]
    assert first != second
    assert (await api_client.delete(f"/addresses/{second}", headers=headers)).status_code == 204
    result = await api_client.get(
        "/addresses", headers=headers, params={"include_archived": "true"}
    )
    assert {r["id"] for r in result.json()["items"] if r["archived_at"]} == {first, second}


@pytest.mark.asyncio
async def test_order_retains_original_addresses(
    api_client: AsyncClient, operators: dict[str, int]
) -> None:
    """Read the same geographic fields after replacing a visible address revision."""
    order_id = await new_order(api_client)
    headers = await login(api_client, "customer")
    replacement = await api_client.post(
        "/addresses/101/replace",
        headers=headers,
        json={"zone_id": 2, "street": "New Street", "building": "3"},
    )
    assert replacement.status_code == 201, replacement.text
    order = await api_client.get(f"/orders/{order_id}", headers=headers)
    assert order.json()["pickup_address"]["street"] == "First Street"
    assert order.json()["pickup_address"]["archived_at"] is not None


@pytest.mark.asyncio
async def test_signup_login_and_no_role_escalation(api_client: AsyncClient) -> None:
    """Register customers, reject duplicate emails and keep password hashes private."""
    payload = {
        "email": "signup@example.com",
        "password": DEMO_PASSWORD,
        "full_name": "New Customer",
    }
    escalation = await api_client.post("/auth/register", json=payload | {"role": "DISPATCHER"})
    assert escalation.status_code == 422
    account = await api_client.post("/auth/register", json=payload)
    assert account.status_code == 201, account.text
    assert account.json()["role"] == "CUSTOMER" and "password_hash" not in account.json()
    assert (await api_client.post("/auth/register", json=payload)).status_code == 409
    assert (
        await api_client.get("/users/me", headers=await login(api_client, "signup"))
    ).status_code == 200
