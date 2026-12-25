"""Проверки жизненного цикла заказа через HTTP от имени разных ролей."""

from datetime import datetime

import pytest
from httpx import AsyncClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine

from tests.sample import assign_order, login, new_order, order_payload


@pytest.mark.asyncio
async def test_create_order_and_parcels(
    api_client: AsyncClient, operators: dict[str, int]
) -> None:
    """Проверяет позиции посылок, получателя и первое событие истории."""
    order_id = await new_order(api_client)
    headers = await login(api_client, "customer")
    response = await api_client.get(f"/orders/{order_id}", headers=headers)
    assert response.status_code == 200, response.text
    body = response.json()
    assert [p["position"] for p in body["parcels"]] == [1, 2]
    assert body["recipient_phone"] == order_payload()["recipient_phone"]
    response = await api_client.get(f"/orders/{order_id}/history", headers=headers)
    assert response.json()["items"][0]["new_status"] == "CREATED"


@pytest.mark.asyncio
async def test_assign_courier(api_client: AsyncClient, operators: dict[str, int]) -> None:
    """Проверяет назначение, список работ курьера и запрет назначения для клиента."""
    order_id = await new_order(api_client)
    await assign_order(api_client, order_id)
    response = await api_client.get(
        "/orders",
        headers=await login(api_client, "courier"),
        params={"status": "ASSIGNED", "limit": 1, "sort": "due_at"},
    )
    assert response.status_code == 200, response.text
    assert response.json()["items"][0]["id"] == order_id
    forbidden = await api_client.post(
        f"/dispatch/orders/{order_id}/assign",
        headers=await login(api_client, "customer"),
        json={"courier_id": 202},
    )
    assert forbidden.status_code == 403


@pytest.mark.asyncio
async def test_pickup_and_complete(api_client: AsyncClient, operators: dict[str, int]) -> None:
    """Проверяет забор, вручение и чтение единственного результата."""
    order_id = await new_order(api_client)
    assignment_id = await assign_order(api_client, order_id)
    headers = await login(api_client, "courier")
    early = await api_client.post(f"/deliveries/{order_id}/complete", headers=headers)
    assert early.status_code == 409
    picked = await api_client.post(f"/deliveries/{order_id}/pickup", headers=headers)
    assert picked.status_code == 200 and picked.json()["picked_up_at"]
    completed = await api_client.post(f"/deliveries/{order_id}/complete", headers=headers)
    assert completed.status_code == 201, completed.text
    assert completed.json()["assignment_id"] == assignment_id
    assert (
        await api_client.post(f"/deliveries/{order_id}/complete", headers=headers)
    ).status_code == 409
    result = await api_client.get(
        f"/orders/{order_id}/result", headers=await login(api_client, "customer")
    )
    assert result.status_code == 200 and result.json()["outcome"] == "DELIVERED"


@pytest.mark.asyncio
async def test_delivery_times_after_clock_moves_back(
    api_client: AsyncClient, db_engine: AsyncEngine, operators: dict[str, int]
) -> None:
    """Проверяет забор и завершение, когда часы отстают от времени назначения."""
    order_id = await new_order(api_client)
    assignment_id = await assign_order(api_client, order_id)
    async with db_engine.begin() as conn:
        assigned = await conn.scalar(
            text("""
                UPDATE courier.courier_assignments
                SET assigned_at = clock_timestamp() + interval '1 hour'
                WHERE id = :id RETURNING assigned_at
            """),
            {"id": assignment_id},
        )

    headers = await login(api_client, "courier")
    picked = await api_client.post(f"/deliveries/{order_id}/pickup", headers=headers)
    assert picked.status_code == 200, picked.text
    assert datetime.fromisoformat(picked.json()["picked_up_at"]) == assigned

    completed = await api_client.post(f"/deliveries/{order_id}/complete", headers=headers)
    assert completed.status_code == 201, completed.text
    assert datetime.fromisoformat(completed.json()["finished_at"]) == assigned


@pytest.mark.asyncio
async def test_fail_only_after_return(api_client: AsyncClient, operators: dict[str, int]) -> None:
    """Проверяет сохранение активной работы до подтверждения возврата с причиной."""
    order_id = await new_order(api_client)
    await assign_order(api_client, order_id)
    headers = await login(api_client, "courier")
    assert (
        await api_client.post(f"/deliveries/{order_id}/pickup", headers=headers)
    ).status_code == 200
    for confirmation in (False, 1):
        refused = await api_client.post(
            f"/deliveries/{order_id}/fail",
            headers=headers,
            json={"returned_to_sender": confirmation, "failure_reason": "Absent"},
        )
        assert refused.status_code == 422
    order = await api_client.get(f"/orders/{order_id}", headers=headers)
    assert order.json()["status"] == "IN_TRANSIT"
    result = await api_client.post(
        f"/deliveries/{order_id}/fail",
        headers=headers,
        json={"returned_to_sender": True, "failure_reason": "Absent"},
    )
    assert result.status_code == 201 and result.json()["outcome"] == "FAILED"


@pytest.mark.asyncio
async def test_cancel_before_pickup(api_client: AsyncClient, operators: dict[str, int]) -> None:
    """Проверяет отмену заказа и освобождение назначенного курьера."""
    order_id = await new_order(api_client)
    await assign_order(api_client, order_id)
    response = await api_client.post(
        f"/orders/{order_id}/cancel", headers=await login(api_client, "customer")
    )
    assert response.status_code == 200, response.text
    assert response.json()["status"] == "CANCELLED"
    await assign_order(api_client, await new_order(api_client))


@pytest.mark.asyncio
async def test_reject_cancel_after_pickup(
    api_client: AsyncClient, operators: dict[str, int]
) -> None:
    """Проверяет запрет отмены после забора и сохранение статуса IN_TRANSIT."""
    order_id = await new_order(api_client)
    await assign_order(api_client, order_id)
    await api_client.post(
        f"/deliveries/{order_id}/pickup", headers=await login(api_client, "courier")
    )
    headers = await login(api_client, "customer")
    assert (
        await api_client.post(f"/orders/{order_id}/cancel", headers=headers)
    ).status_code == 409
    order = await api_client.get(f"/orders/{order_id}", headers=headers)
    assert order.json()["status"] == "IN_TRANSIT"


@pytest.mark.asyncio
async def test_reassignment_and_unassignment(
    api_client: AsyncClient, operators: dict[str, int]
) -> None:
    """Проверяет сохранение истории обоих назначений при замене и снятии."""
    order_id = await new_order(api_client)
    old_id = await assign_order(api_client, order_id)
    route = f"/dispatch/orders/{order_id}"
    headers = await login(api_client, "dispatcher")
    replace = await api_client.post(
        f"{route}/reassign",
        headers=headers,
        json={"expected_assignment_id": old_id, "courier_id": 202},
    )
    assert replace.status_code == 201, replace.text
    new_id = replace.json()["id"]
    stale = await api_client.post(
        f"{route}/unassign", headers=headers, json={"expected_assignment_id": old_id}
    )
    assert stale.status_code == 409
    release = await api_client.post(
        f"{route}/unassign", headers=headers, json={"expected_assignment_id": new_id}
    )
    assert release.status_code == 200
    history = await api_client.get(f"{route}/assignments", headers=headers)
    assert [a["end_reason"] for a in history.json()["items"]] == ["REASSIGNED", "UNASSIGNED"]


@pytest.mark.asyncio
async def test_replace_parcels_is_atomic_and_scoped(
    api_client: AsyncClient, operators: dict[str, int]
) -> None:
    """Проверяет сохранение состава при чужом запросе или превышении лимита веса."""
    order = await new_order(api_client)
    customer = await login(api_client, "customer")
    path = f"/orders/{order}"
    replacement = {
        "service_level_id": 101,
        "parcels": [{"description": "Letter", "weight_kg": "2"}],
    }
    assert (
        await api_client.put(path, headers=await login(api_client, "other"), json=replacement)
    ).status_code == 404
    changed = await api_client.put(path, headers=customer, json=replacement)
    assert changed.status_code == 200
    assert [p["description"] for p in changed.json()["parcels"]] == ["Letter"]
    excess = replacement | {"parcels": [{"description": "Heavy", "weight_kg": "11"}]}
    assert (await api_client.put(path, headers=customer, json=excess)).status_code == 400
    assert (await api_client.get(path, headers=customer)).json() == changed.json()
    ident = await assign_order(api_client, order)
    dispatcher = await login(api_client, "dispatcher")
    response = await api_client.post(
        f"/dispatch/orders/{order}/unassign",
        headers=dispatcher,
        json={"expected_assignment_id": ident},
    )
    assert response.status_code == 200
    assert (await api_client.put(path, headers=customer, json=replacement)).status_code == 409
