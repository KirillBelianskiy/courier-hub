"""Exercise two independent sessions and inspect rollback from outside each transaction."""

import asyncio

import pytest
from httpx import AsyncClient
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import AsyncEngine, async_sessionmaker

from tests.sample import assignment, insert_order, new_order

pytestmark = pytest.mark.asyncio


async def order_ids(engine: AsyncEngine, count: int) -> list[int]:
    """Insert the requested number of orders in one committed setup transaction."""
    async with async_sessionmaker(engine).begin() as session:
        return [await insert_order(session) for _ in range(count)]


async def state(engine: AsyncEngine) -> tuple[list[str], list[tuple[int, int]], int, int]:
    """Read committed order states, active assignments, audit events and outcomes."""
    async with engine.connect() as conn:
        statuses = list(
            await conn.scalars(text("SELECT status FROM courier.delivery_orders ORDER BY id"))
        )
        active = await conn.execute(
            text(
                "SELECT order_id, courier_id FROM courier.courier_assignments "
                "WHERE ended_at IS NULL"
            )
        )
        audit = await conn.scalar(text("SELECT count(*) FROM courier.audit_log"))
        outcomes = await conn.scalar(text("SELECT count(*) FROM courier.delivery_attempts"))
        return statuses, [(a, b) for a, b in active], int(audit), int(outcomes)


async def test_orders_share_terms_but_block_new_sla(
    db_engine: AsyncEngine, api_client: AsyncClient, operators: dict[str, int]
) -> None:
    """The second order may commit while a tariff edit must wait for the first order."""
    async with async_sessionmaker(db_engine).begin() as first:
        first_id = await insert_order(first)
        second_id = await asyncio.wait_for(new_order(api_client), timeout=8)
        assert second_id != first_id
        edit = await blocked_statement(
            db_engine, "UPDATE courier.service_levels SET sla_minutes=90 WHERE id=:o", 101
        )
    assert await asyncio.wait_for(edit, 8) == "CH409"
    async with db_engine.connect() as observer:
        assert (
            await observer.scalar(
                text(
                    "SELECT count(*) FROM courier.delivery_orders "
                    "WHERE due_at - created_at = interval '60 minutes'"
                )
            )
            == 2
        )


async def test_assignment_transaction_commits(
    db_engine: AsyncEngine, operators: dict[str, int]
) -> None:
    """Observe the assignment and its audit only after commit."""
    [order] = await order_ids(db_engine, 1)
    async with async_sessionmaker(db_engine).begin() as session:
        await assignment(session, order)
        assert (await state(db_engine))[:2] == (["CREATED"], [])
    assert await state(db_engine) == (["ASSIGNED"], [(order, 201)], 3, 0)


async def test_assignment_failure_rolls_back(
    db_engine: AsyncEngine, operators: dict[str, int]
) -> None:
    """Force a database error after reservation and observe the original state."""
    [order] = await order_ids(db_engine, 1)
    with pytest.raises(DBAPIError):
        async with async_sessionmaker(db_engine).begin() as session:
            await assignment(session, order)
            await session.execute(text("SELECT 1 / 0"))
    assert await state(db_engine) == (["CREATED"], [], 1, 0)


async def test_completion_failure_rolls_back(
    db_engine: AsyncEngine, operators: dict[str, int]
) -> None:
    """Roll back completion, assignment closure, status and trigger effects together."""
    [order] = await order_ids(db_engine, 1)
    async with async_sessionmaker(db_engine).begin() as session:
        await assignment(session, order)
        await session.execute(text("SELECT courier.confirm_pickup(:o, 201)"), {"o": order})
    before = await state(db_engine)
    with pytest.raises(DBAPIError):
        async with async_sessionmaker(db_engine).begin() as session:
            await session.execute(
                text("SELECT courier.complete_delivery(:o,201,'DELIVERED',NULL)"), {"o": order}
            )
            await session.execute(text("SELECT 1 / 0"))
    assert await state(db_engine) == before


async def compete(
    db_engine: AsyncEngine, orders: tuple[int, int], couriers: tuple[int, int]
) -> list[str]:
    """Hold the first reservation open until a separate backend is visibly blocked."""
    factory = async_sessionmaker(db_engine)
    async with factory() as first, factory() as second:
        async with first.begin():
            pid = await second.scalar(text("SELECT pg_backend_pid()"))
            await assignment(first, orders[0], couriers[0])
            task = asyncio.create_task(assignment(second, orders[1], couriers[1], dispatcher=302))
            try:
                async with db_engine.connect() as observer:
                    async with asyncio.timeout(8):
                        while not await observer.scalar(
                            text("SELECT cardinality(pg_blocking_pids(:pid)) > 0"), {"pid": pid}
                        ):
                            await asyncio.sleep(0.02)
            except BaseException:
                task.cancel()
                await asyncio.gather(task, return_exceptions=True)
                raise
        with pytest.raises(DBAPIError) as clash:
            await asyncio.wait_for(task, timeout=8)
        await second.rollback()
        return [str(getattr(clash.value.orig, "sqlstate", ""))]


async def test_two_orders_compete_for_same_courier(
    db_engine: AsyncEngine, operators: dict[str, int]
) -> None:
    """Two dispatchers competing for one courier yield one commit and one conflict."""
    first, second = await order_ids(db_engine, 2)
    assert await compete(db_engine, (first, second), (201, 201)) == ["CH409"]
    assert (await state(db_engine))[:2] == (["ASSIGNED", "CREATED"], [(first, 201)])


async def test_two_couriers_compete_for_same_order(
    db_engine: AsyncEngine, operators: dict[str, int]
) -> None:
    """Two independent sessions competing for one order preserve a single reservation."""
    [order] = await order_ids(db_engine, 1)
    assert await compete(db_engine, (order, order), (201, 202)) == ["CH409"]
    assert (await state(db_engine))[:2] == (["ASSIGNED"], [(order, 201)])


async def test_failed_reassign_preserves_original(
    db_engine: AsyncEngine, operators: dict[str, int]
) -> None:
    """An unavailable replacement leaves the old assignments and audit untouched."""
    first, second = await order_ids(db_engine, 2)
    async with async_sessionmaker(db_engine).begin() as session:
        old_id = await assignment(session, first, 201)
        await assignment(session, second, 202)
    before = await state(db_engine)
    async with db_engine.connect() as observer:
        history = await observer.scalar(text("SELECT count(*) FROM courier.order_status_history"))
    with pytest.raises(DBAPIError, match="Courier unavailable"):
        async with async_sessionmaker(db_engine).begin() as session:
            await session.execute(
                text("SELECT courier.release_assignment(:o, :a, 301, 202)"),
                {"o": first, "a": old_id},
            )
    assert await state(db_engine) == before
    async with db_engine.connect() as observer:
        assert (
            await observer.scalar(text("SELECT count(*) FROM courier.order_status_history"))
            == history
        )
        assert (
            await observer.scalar(
                text(
                    "SELECT id FROM courier.courier_assignments "
                    "WHERE order_id=:o AND ended_at IS NULL"
                ),
                {"o": first},
            )
            == old_id
        )


async def test_naive_check_then_insert_overbooks_a_disposable_table(
    db_engine: AsyncEngine,
) -> None:
    """Demonstrate the unprotected anomaly without touching any operational constraint."""
    async with db_engine.begin() as conn:
        await conn.exec_driver_sql(
            "CREATE TABLE courier.naive_reservations(order_id int, courier_id int)"
        )
    query = text("SELECT count(*) FROM courier.naive_reservations WHERE courier_id = 201")
    async with db_engine.begin() as first, db_engine.begin() as second:
        assert await first.scalar(query) == 0
        assert await second.scalar(query) == 0
        await first.exec_driver_sql("INSERT INTO courier.naive_reservations VALUES (1, 201)")
        await second.exec_driver_sql("INSERT INTO courier.naive_reservations VALUES (2, 201)")
    async with db_engine.connect() as conn:
        assert await conn.scalar(query) == 2


@pytest.mark.parametrize(
    ("mutation", "conflict"),
    [
        ("UPDATE courier.courier_profiles SET is_available=false WHERE user_id=201", "CH409"),
        ("DELETE FROM courier.courier_zones WHERE courier_id=201 AND zone_id=2", "CH400"),
        ("SELECT courier.deactivate_account(201)", "CH409"),
    ],
)
async def test_dispatch_rechecks_courier_after_wait(
    db_engine: AsyncEngine, operators: dict[str, int], mutation: str, conflict: str
) -> None:
    """A dispatcher waiting on the profile must see the committed eligibility change."""
    [order] = await order_ids(db_engine, 1)
    async with db_engine.begin() as writer:
        await writer.exec_driver_sql(mutation)
        task = await blocked_statement(
            db_engine, "SELECT courier.assign_courier(:o,201,301)", order
        )
    assert await asyncio.wait_for(task, 8) == conflict
    assert await state(db_engine) == (["CREATED"], [], 1, 0)


@pytest.mark.parametrize(
    "mutation",
    [
        "INSERT INTO courier.parcels(order_id,position,description,weight_kg) "
        "VALUES (:o,2,'More',1)",
        "DELETE FROM courier.courier_zones WHERE courier_id=201 AND zone_id=2",
        "SELECT courier.deactivate_account(201)",
    ],
)
async def test_dispatch_freezes_route_and_contents(
    db_engine: AsyncEngine, operators: dict[str, int], mutation: str
) -> None:
    """A just-committed reservation protects parcels, membership and account activity."""
    [order] = await order_ids(db_engine, 1)
    async with async_sessionmaker(db_engine).begin() as writer:
        await assignment(writer, order)
        task = await blocked_statement(db_engine, mutation, order)
    assert await asyncio.wait_for(task, 8) == "CH409"
    assert await state(db_engine) == (["ASSIGNED"], [(order, 201)], 3, 0)
    async with db_engine.connect() as observer:
        assert await observer.scalar(text("SELECT count(*) FROM courier.parcels")) == 1
        assert await observer.scalar(text("SELECT count(*) FROM courier.courier_zones")) == 4
        assert await observer.scalar(text("SELECT is_active FROM courier.users WHERE id=201"))


async def blocked_statement(engine: AsyncEngine, statement: str, order: int) -> asyncio.Task[str]:
    """Start an independent transaction and wait until PostgreSQL confirms a lock wait."""
    pid = asyncio.get_running_loop().create_future()

    async def execute() -> str:
        try:
            async with engine.begin() as conn:
                pid.set_result(await conn.scalar(text("SELECT pg_backend_pid()")))
                await conn.execute(text(statement), {"o": order})
        except DBAPIError as error:
            return str(getattr(error.orig, "sqlstate", ""))
        return "committed"

    task = asyncio.create_task(execute())
    try:
        async with asyncio.timeout(8), engine.connect() as observer:
            backend = await pid
            while not await observer.scalar(
                text("SELECT cardinality(pg_blocking_pids(:pid)) > 0"), {"pid": backend}
            ):
                if task.done():
                    pytest.fail(f"Expected a lock wait, got {task.result()}")
                await asyncio.sleep(0.02)
    except BaseException:
        task.cancel()
        await asyncio.gather(task, return_exceptions=True)
        raise
    return task
