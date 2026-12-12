"""Run three complete HTTP workflows against the local, seeded demo database."""

import asyncio
from datetime import datetime, timedelta
from typing import Any
from zoneinfo import ZoneInfo

import httpx

from app.core.config import get_settings


def check(condition: bool, message: str) -> None:
    """Keep checks enabled even when Python runs with optimization."""
    if not condition:
        raise RuntimeError(message)


async def demonstrate(client: httpx.AsyncClient, password: str, timezone: str) -> None:
    """Exercise only public HTTP operations, never the application's database session."""
    health = await client.get("/health")
    check(
        health.status_code == 200 and health.headers.get("X-Courier-Demo") == "1",
        "Сервер не подтвердил подключение к демонстрационной БД",
    )
    for path in ("/docs", "/openapi.json"):
        response = await client.get(path)
        check(response.status_code == 200, f"Недоступен {path}")

    tokens: dict[str, str] = {}

    async def request(
        account: str,
        path: str,
        *,
        method: str = "GET",
        status: int = 200,
        body: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        headers = {"Authorization": f"Bearer {tokens[account]}"} if account else {}
        response = await client.request(method, path, headers=headers, json=body)
        check(
            response.status_code == status,
            f"{account} {method} {path} — HTTP {response.status_code}, ожидался {status}",
        )
        result: dict[str, Any] = response.json()
        return result

    customer, dispatcher, first, second = "customer1", "dispatcher", "courier1", "courier2"
    ids: dict[str, int] = {}
    for account, role in (
        (customer, "CUSTOMER"),
        (dispatcher, "DISPATCHER"),
        (first, "COURIER"),
        (second, "COURIER"),
    ):
        token = await request(
            "",
            "/auth/login",
            method="POST",
            body={"email": f"{account}@example.com", "password": password},
        )
        tokens[account] = token["access_token"]
        me = await request(account, "/users/me")
        check(me["role"] == role, f"Неожиданная роль {account}")
        ids[account] = me["id"]

    async def free() -> set[int]:
        return {
            row["user_id"]
            for row in (await request(dispatcher, "/couriers/available?limit=100"))["items"]
        }

    check(
        {ids[first], ids[second]} <= await free(),
        "Оба демонстрационных курьера должны быть свободны",
    )
    addresses = (await request(customer, "/addresses"))["items"]
    levels = (await request(customer, "/service-levels"))["items"]
    check(len(addresses) >= 2 and bool(levels), "Не хватает адресов или тарифов")
    payload = {
        "pickup_address_id": addresses[0]["id"],
        "dropoff_address_id": addresses[1]["id"],
        "service_level_id": levels[0]["id"],
        "recipient_name": "Анна Иванова",
        "recipient_phone": "+79990000000",
        "parcels": [
            {"description": "Книги", "weight_kg": "1.2"},
            {"description": "Письмо", "weight_kg": "0.05"},
        ],
    }

    async def create_assigned() -> tuple[int, int]:
        order = await request(customer, "/orders", method="POST", body=payload, status=201)
        check(order["status"] == "CREATED" and len(order["parcels"]) == 2, "Ошибка создания")
        oid = order["id"]
        assignment = await request(
            dispatcher,
            f"/dispatch/orders/{oid}/assign",
            method="POST",
            body={"courier_id": ids[first]},
            status=201,
        )
        check(
            assignment["courier_id"] == ids[first] and assignment["order_id"] == oid,
            "Ошибка назначения",
        )
        return oid, assignment["id"]

    async def verify(oid: int, states: list[str], reasons: list[str]) -> None:
        order = await request(customer, f"/orders/{oid}")
        history = await request(customer, f"/orders/{oid}/history")
        jobs = await request(dispatcher, f"/dispatch/orders/{oid}/assignments")
        check(
            order["status"] == states[-1]
            and [e["new_status"] for e in history["items"]] == states,
            f"Неверная история заказа {oid}",
        )
        check(
            [a["end_reason"] for a in jobs["items"]] == reasons
            and all(a["ended_at"] for a in jobs["items"]),
            f"Ошибка закрытия назначений {oid}",
        )
        check({ids[first], ids[second]} <= await free(), "Курьер не освобождён")
        print(f"Заказ {oid} — {' → '.join(states)}")

    days = []
    for courier, outcome in ((first, "DELIVERED"), (second, "FAILED")):
        oid, aid = await create_assigned()
        states = ["CREATED", "ASSIGNED"]
        reasons = []
        if courier == second:
            replacement = await request(
                dispatcher,
                f"/dispatch/orders/{oid}/reassign",
                method="POST",
                status=201,
                body={"expected_assignment_id": aid, "courier_id": ids[second]},
            )
            check(
                replacement["id"] != aid and replacement["courier_id"] == ids[second],
                "Ошибка замены",
            )
            aid = replacement["id"]
            states.extend(["CREATED", "ASSIGNED"])
            reasons.append("REASSIGNED")
            await request(first, f"/orders/{oid}", status=404)
        pickup = await request(courier, f"/deliveries/{oid}/pickup", method="POST")
        check(pickup["id"] == aid and bool(pickup["picked_up_at"]), "Забор не зафиксирован")
        action = "complete" if courier == first else "fail"
        body = (
            None
            if courier == first
            else {"returned_to_sender": True, "failure_reason": "Получатель отсутствует"}
        )
        attempt = await request(
            courier, f"/deliveries/{oid}/{action}", method="POST", body=body, status=201
        )
        result = await request(customer, f"/orders/{oid}/result")
        check(
            result == attempt and result["outcome"] == outcome and result["assignment_id"] == aid,
            "Результат не соответствует исполнителю",
        )
        days.append(
            datetime.fromisoformat(result["finished_at"]).astimezone(ZoneInfo(timezone)).date()
        )
        await verify(oid, states + ["IN_TRANSIT", outcome], reasons + ["FINISHED"])

    oid, _ = await create_assigned()
    await request(customer, f"/orders/{oid}/cancel", method="POST")
    await verify(oid, ["CREATED", "ASSIGNED", "CANCELLED"], ["CANCELLED"])
    refresh = await request(dispatcher, "/analytics/views/refresh", method="POST")
    check(refresh["view_name"] == "mv_zone_daily_statistics", "Ошибка обновления статистики")
    period = f"date_from={min(days)}&date_to={max(days) + timedelta(days=1)}"
    daily = await request(dispatcher, f"/analytics/daily-dynamics?{period}")
    metrics = await request(dispatcher, f"/analytics/courier-performance?{period}")
    by_id = {row["courier_id"]: row for row in metrics["items"]}
    check(
        by_id[ids[first]]["successful"] >= 1 and by_id[ids[second]]["failed"] >= 1,
        "Результаты отсутствуют в отчёте курьеров",
    )
    check(sum(r["total"] for r in daily["items"]) >= 2, "Неполная статистика за день")
    check(
        (await request(dispatcher, "/analytics/zone-workload"))["total"] >= 1, "Отсутствуют зоны"
    )
    print("Отчёты курьеров, зон и дневная статистика проверены")


async def main() -> None:
    """Refuse remote hosts, redirects and ordinary databases."""
    settings = get_settings()
    if not settings.db_name.endswith("_demo") or not settings.demo_password:
        raise SystemExit("Требуются отдельная БД *_demo и DEMO_PASSWORD")
    async with httpx.AsyncClient(
        base_url=f"http://127.0.0.1:{settings.http_port}", timeout=30, trust_env=False
    ) as client:
        await demonstrate(
            client, settings.demo_password.get_secret_value(), settings.city_timezone
        )


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (RuntimeError, httpx.HTTPError) as error:
        raise SystemExit(str(error)) from None
