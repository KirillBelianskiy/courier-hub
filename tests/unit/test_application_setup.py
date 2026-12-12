"""Проверки маршрутов и воспроизводимости наборов без сервера PostgreSQL."""

from datetime import UTC, datetime

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import create_mock_engine
from sqlalchemy.engine.mock import MockConnection

from app.core.http import SQL_ERRORS
from app.db.models import Base
from app.main import app
from scripts.generate_data import (
    DatasetScale,
    GenerationPlan,
    dataset_row_count,
    generate_dataset,
    validate_generated_data,
)


@pytest.mark.asyncio
async def test_openapi_and_unauthenticated_request() -> None:
    """Проверяет доступ к Swagger и ответ с WWW-Authenticate без обращения к базе."""
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        assert (await client.get("/docs")).status_code == 200
        schema = (await client.get("/openapi.json")).json()
        operations = [
            method for operations in schema["paths"].values() for method in operations.values()
        ]
        assert len({op["operationId"] for op in operations}) == len(operations) >= 54
        assert schema["components"]["securitySchemes"]["BearerAuth"]["bearerFormat"] == "JWT"
        assert all("501" not in op["responses"] for op in operations)
        response = await client.get("/orders")
        assert (
            response.status_code == 401
            and response.json()["detail"]["code"] == "invalid_credentials"
        )


def test_sqlalchemy_postgres_metadata_compiles() -> None:
    """Компилирует декларативную схему и проверяет два частичных уникальных индекса."""
    statements: list[str] = []
    engine: MockConnection = create_mock_engine(
        "postgresql+asyncpg://",
        lambda ddl, *args, **kw: statements.append(str(ddl.compile(dialect=engine.dialect))),
    )
    Base.registry.configure()
    Base.metadata.create_all(engine)
    sql = "\n".join(statements)
    assert sql.count("CREATE TABLE courier.") == 12
    assert "CREATE UNIQUE INDEX uq_assignments_active_courier" in sql
    assert "CREATE UNIQUE INDEX uq_assignments_active_order" in sql
    assert "FOREIGN KEY(assignment_id, order_id)" in sql


@pytest.mark.parametrize(
    ("scale", "minimum"), [(DatasetScale.STANDARD, 1000), (DatasetScale.LOAD, 100000)]
)
def test_generated_dataset_sizes(scale: DatasetScale, minimum: int) -> None:
    """Проверяет объём двух наборов и наличие всех операционных статусов заказа."""
    plan = GenerationPlan(scale=scale, seed=42, reference_at=datetime(2026, 12, 1, 12, tzinfo=UTC))
    dataset = generate_dataset(plan)
    assert dataset_row_count(dataset) >= minimum
    assert not validate_generated_data(dataset, plan)
    assert {row.status.value for row in dataset.orders} == {
        "CREATED",
        "ASSIGNED",
        "IN_TRANSIT",
        "DELIVERED",
        "FAILED",
        "CANCELLED",
    }


def test_sqlstate_translation() -> None:
    """Проверяет соответствие ошибок уникальности и конкуренции публичным HTTP-ответам."""
    assert SQL_ERRORS["23505"][0] == 409
    assert SQL_ERRORS["CH409"][0] == 409
    assert SQL_ERRORS["40P01"][0] == 503
    assert SQL_ERRORS["40001"][0] == 503


def test_replay_preserves_both_reservation_timelines() -> None:
    """Проверяет независимость пакетов и доступность двух курьеров для демонстрации."""
    from scripts.bulk_load import assignment_batches

    plan = GenerationPlan(
        scale=DatasetScale.STANDARD, seed=42, reference_at=datetime(2026, 12, 1, tzinfo=UTC)
    )
    data = generate_dataset(plan)
    timeline: dict[tuple[str, int], datetime] = {}
    seen = set()
    for batch in assignment_batches(data.assignments, 11):
        assert (
            len({r.order_id for r in batch})
            == len({r.courier_id for r in batch})
            == len(batch)
            <= 11
        )
        for row in batch:
            for key in (("order", row.order_id), ("courier", row.courier_id)):
                assert timeline.get(key, row.assigned_at) <= row.assigned_at
                timeline[key] = row.ended_at or datetime.max.replace(tzinfo=UTC)
            seen.add(row.id)
            assert row.ended_at or row.courier_id not in (2, 3)
    assert len(seen) == len(data.assignments)
    data.attempts[0].finished_at = plan.reference_at
    assert any(
        issue.entity == "delivery_attempts" for issue in validate_generated_data(data, plan)
    )


def test_swagger_roles_examples_and_deadline_semantics() -> None:
    """Проверяет описания ролей и корректность примеров запросов в Swagger."""
    from app.modules.assignments.schemas import AssignmentRead
    from app.modules.orders.schemas import OrderCreate

    schema = app.openapi()
    for path in schema["paths"].values():
        for op in path.values():
            assert all(role in op["description"] for role in op["x-roles"])
            assert bool(op.get("security")) == bool(op["x-roles"])
    models = schema["components"]["schemas"]
    OrderCreate.model_validate(models["OrderCreate"]["examples"][0])
    AssignmentRead.model_validate(models["AssignmentRead"]["examples"][0])
    for route in ("pending-orders", "active-deliveries", "zone-workload"):
        parameters = schema["paths"][f"/analytics/{route}"]["get"]["parameters"]
        assert "текущие" in next(p["description"] for p in parameters if p["name"] == "as_of")


@pytest.mark.asyncio
async def test_database_disconnect_does_not_expose_driver_text() -> None:
    """Проверяет обработку разрыва подключения без SQLSTATE как временной ошибки."""
    from fastapi import Request
    from sqlalchemy.exc import DBAPIError

    from app.core.http import handle_database_error

    error = DBAPIError("private query", {}, OSError("private error"), connection_invalidated=True)
    response = await handle_database_error(Request({"type": "http"}), error)
    assert response.status_code == 503
    assert b"database_unavailable" in response.body and b"private" not in response.body


@pytest.mark.asyncio
async def test_validation_does_not_echo_password() -> None:
    """Проверяет, что ошибка регистрации не раскрывает поля тела запроса."""
    from sqlalchemy.ext.asyncio import async_sessionmaker

    from app.db.session import get_session

    async with async_sessionmaker()() as session:
        app.dependency_overrides[get_session] = lambda: session
        try:
            async with AsyncClient(
                transport=ASGITransport(app=app), base_url="http://test"
            ) as client:
                response = await client.post(
                    "/auth/register", json={"password": "private", "role": "DISPATCHER"}
                )
        finally:
            del app.dependency_overrides[get_session]
    assert response.status_code == 422
    assert "private" not in response.text and "DISPATCHER" not in response.text


def test_seed_rejects_overlapping_reservations() -> None:
    """Проверяет допустимость смежных назначений и запрет пересечений по заказу или курьеру."""
    from datetime import timedelta

    from app.common.enums import AssignmentEndReason

    plan = GenerationPlan(
        scale=DatasetScale.STANDARD, seed=42, reference_at=datetime(2026, 12, 1, tzinfo=UTC)
    )
    data = generate_dataset(plan)
    assert not validate_generated_data(data, plan)
    prior = next(a for a in data.assignments if a.end_reason == AssignmentEndReason.REASSIGNED)
    assert prior.ended_at is not None
    prior.ended_at += timedelta(seconds=1)
    assert any(
        "Overlapping order" in issue.message for issue in validate_generated_data(data, plan)
    )
    prior.ended_at -= timedelta(seconds=1)

    active = next(a for a in data.assignments if a.ended_at is None)
    previous = max(
        (a for a in data.assignments if a.courier_id == active.courier_id and a.ended_at),
        key=lambda a: a.assigned_at,
    )
    previous.ended_at = active.assigned_at + timedelta(seconds=1)
    assert any(
        "Overlapping courier" in issue.message for issue in validate_generated_data(data, plan)
    )
