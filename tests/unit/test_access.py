"""Проверки входа, ролей и доступа к ресурсам."""

from datetime import UTC, datetime, timedelta
from secrets import token_urlsafe

import jwt
import pytest
from httpx import AsyncClient
from pydantic import SecretStr
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.enums import UserRole
from app.core.config import Settings
from app.core.exceptions import AccessDenied, AuthenticationError
from app.core.security import Actor, ensure_role
from app.modules.auth.service import AuthService
from app.modules.users.repository import UserRepository
from tests.sample import assign_order, login, new_order


def test_customer_cannot_dispatch() -> None:
    """Проверяет запрет назначения курьера для неподходящей роли."""
    with pytest.raises(AccessDenied):
        ensure_role(Actor(101, UserRole.CUSTOMER), UserRole.DISPATCHER)


@pytest.mark.asyncio
async def test_inactive_account_is_rejected(
    api_client: AsyncClient, operators: dict[str, int]
) -> None:
    """Проверяет отклонение токена после деактивации учётной записи."""
    customer = await login(api_client, "customer")
    dispatcher = await login(api_client, "dispatcher")
    response = await api_client.post("/users/101/deactivate", headers=dispatcher)
    assert response.status_code == 200, response.text
    response = await api_client.get("/users/me", headers=customer)
    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"


@pytest.mark.asyncio
async def test_customer_cannot_read_another_order(
    api_client: AsyncClient, operators: dict[str, int]
) -> None:
    """Проверяет, что чужой клиент не видит заказ и его историю."""
    order_id = await new_order(api_client)
    headers = await login(api_client, "other")
    for suffix in ("", "/history", "/result"):
        assert (
            await api_client.get(f"/orders/{order_id}{suffix}", headers=headers)
        ).status_code == 404


@pytest.mark.asyncio
async def test_courier_cannot_complete_another_assignment(
    api_client: AsyncClient, operators: dict[str, int]
) -> None:
    """Проверяет запрет завершения чужого назначения."""
    order_id = await new_order(api_client)
    await assign_order(api_client, order_id)
    headers = await login(api_client, "replacement")
    result = await api_client.post(f"/deliveries/{order_id}/complete", headers=headers)
    assert result.status_code == 404, result.text


def test_jwt_round_trip_and_expiry() -> None:
    """Проверяет действительный JWT и отклонение подписанного токена с истекшим сроком."""
    secret = token_urlsafe(48)
    session = AsyncSession()
    settings = Settings(jwt_secret=SecretStr(secret))
    service = AuthService(session, UserRepository(session), settings)
    actor = Actor(201, UserRole.COURIER)
    token = service.create_access_token(actor)
    assert service.verify_access_token(token.access_token).user_id == 201
    assert service.verify_access_token(token.access_token).role == UserRole.COURIER
    now = datetime.now(UTC)
    expired = jwt.encode(
        {
            "sub": "201",
            "role": "COURIER",
            "iss": settings.jwt_issuer,
            "aud": settings.jwt_audience,
            "iat": now - timedelta(minutes=2),
            "exp": now - timedelta(minutes=1),
        },
        secret,
        algorithm="HS256",
    )
    with pytest.raises(AuthenticationError):
        service.verify_access_token(expired)


@pytest.mark.parametrize(
    ("key", "value"),
    [
        ("sub", " 201"),
        ("sub", str(2**63)),
        ("role", "ADMIN"),
        ("iss", "other"),
        ("aud", "other"),
        ("exp", 2**60),
        ("iat", False),
        ("iat", None),
    ],
)
def test_signed_invalid_claims(key: str, value: object) -> None:
    """Проверяет отклонение некорректных полей подписанного JWT до чтения базы."""
    secret = token_urlsafe(48)
    session = AsyncSession()
    service = AuthService(session, UserRepository(session), Settings(jwt_secret=SecretStr(secret)))
    token = service.create_access_token(Actor(201, UserRole.COURIER))
    claims = jwt.decode(
        token.access_token, secret, algorithms=["HS256"], audience=service.settings.jwt_audience
    )
    claims[key] = value
    with pytest.raises(AuthenticationError):
        service.verify_access_token(jwt.encode(claims, secret, algorithm="HS256"))


@pytest.mark.asyncio
async def test_ownership_and_busy_account_guards(
    api_client: AsyncClient, operators: dict[str, int]
) -> None:
    """Проверяет запрет изменения чужих данных и деактивации занятого курьера."""
    order_id = await new_order(api_client)
    other = await login(api_client, "other")
    assert (await api_client.get("/addresses/101", headers=other)).status_code == 404
    assert (await api_client.delete("/addresses/101", headers=other)).status_code == 404
    assert (await api_client.post(f"/orders/{order_id}/cancel", headers=other)).status_code == 404
    await assign_order(api_client, order_id)
    dispatcher = await login(api_client, "dispatcher")
    for user in (201, 301):
        assert (
            await api_client.post(f"/users/{user}/deactivate", headers=dispatcher)
        ).status_code == 409


@pytest.mark.asyncio
async def test_protected_routes_reject_missing_and_disallowed_actors(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Сверяет фактические проверки доступа со Swagger без подключения к базе."""
    import re

    from httpx import ASGITransport

    from app.core.dependencies import get_current_actor
    from app.main import app

    routes = [
        (method, re.sub(r"{[^}]+}", "1", path), operation["x-roles"])
        for path, methods in app.openapi()["paths"].items()
        for method, operation in methods.items()
    ]
    assert {path for _, path, roles in routes if not roles} == {"/auth/login", "/auth/register"}
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        for method, path, roles in routes:
            if roles:
                response = await client.request(method, path)
                assert response.status_code == 401, (method, path, response.text)
                assert response.headers["WWW-Authenticate"] == "Bearer"

        for role in UserRole:
            actor = Actor(101, role)
            monkeypatch.setitem(app.dependency_overrides, get_current_actor, lambda: actor)
            for method, path, roles in routes:
                if roles and role.value not in roles:
                    response = await client.request(method, path)
                    assert response.status_code == 403, (role, method, path, response.text)
                    assert response.json()["detail"]["code"] == "access_denied"
