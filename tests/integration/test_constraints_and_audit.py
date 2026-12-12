"""Verify PostgreSQL constraints and audit independently of the HTTP services."""

import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import AsyncSession

from tests.sample import assignment, insert_order

pytestmark = pytest.mark.asyncio


async def test_reject_invalid_rows(db_session: AsyncSession, operators: dict[str, int]) -> None:
    """Reject bad weights and mismatched address ownership from SQL."""
    with pytest.raises(DBAPIError, match="check constraint"):
        async with db_session.begin():
            await insert_order(db_session, weight="-1")
    with pytest.raises(DBAPIError, match="Invalid order route"):
        async with db_session.begin():
            await insert_order(db_session, dropoff_id=103)


async def test_parcel_changes_after_first_assignment_are_rejected(
    db_session: AsyncSession, operators: dict[str, int]
) -> None:
    """A previous assignment freezes composition even after release."""
    async with db_session.begin():
        order_id = await insert_order(db_session)
        ident = await assignment(db_session, order_id)
        await db_session.execute(
            text("SELECT courier.release_assignment(:o,:a,301,NULL)"), {"o": order_id, "a": ident}
        )
    for statement in (
        "DELETE FROM courier.parcels WHERE order_id = :o",
        "UPDATE courier.parcels SET weight_kg = 2 WHERE order_id = :o",
        "INSERT INTO courier.parcels(order_id,position,description,weight_kg) "
        "VALUES (:o,2,'Bag',1)",
    ):
        with pytest.raises(DBAPIError, match="composition is frozen"):
            async with db_session.begin():
                await db_session.execute(text(statement), {"o": order_id})


async def test_deferred_composition_checks_final_state(
    db_session: AsyncSession, operators: dict[str, int]
) -> None:
    """Commit an atomic replacement but roll back an empty order at transaction end."""
    async with db_session.begin():
        order_id = await insert_order(db_session)
        await db_session.execute(
            text("DELETE FROM courier.parcels WHERE order_id = :o"), {"o": order_id}
        )
        await db_session.execute(
            text(
                "INSERT INTO courier.parcels(order_id,position,description,weight_kg) "
                "VALUES (:o,1,'Bag',1)"
            ),
            {"o": order_id},
        )
    with pytest.raises(DBAPIError, match="composition"):
        async with db_session.begin():
            await insert_order(db_session, parcels=False)
    assert await db_session.scalar(text("SELECT count(*) FROM courier.delivery_orders")) == 1


async def test_duplicate_outcome_is_rejected(
    db_session: AsyncSession, operators: dict[str, int]
) -> None:
    """Reject two final records even if the first already closed the assignment."""
    async with db_session.begin():
        order_id = await insert_order(db_session)
        ident = await assignment(db_session, order_id)
        await db_session.execute(text("SELECT courier.confirm_pickup(:o, 201)"), {"o": order_id})
        await db_session.execute(
            text("SELECT courier.complete_delivery(:o,201,'DELIVERED',NULL)"), {"o": order_id}
        )
    with pytest.raises(DBAPIError, match="unique constraint"):
        async with db_session.begin():
            await db_session.execute(
                text("""
                INSERT INTO courier.delivery_attempts(order_id,assignment_id,outcome,finished_at)
                VALUES (:o,:a,'DELIVERED',now())
            """),
                {"o": order_id, "a": ident},
            )


async def test_audit_order_and_assignment_changes(
    db_session: AsyncSession, operators: dict[str, int]
) -> None:
    """Audit both business entities with before and after images and actor."""
    async with db_session.begin():
        order_id = await insert_order(db_session)
        await assignment(db_session, order_id)
    result = await db_session.execute(
        text(
            "SELECT entity, action::text, actor_id, before_state->>'status', "
            "after_state->>'status' "
            "FROM courier.audit_log ORDER BY id"
        )
    )
    rows = [tuple(row) for row in result]
    assert ("courier_assignments", "INSERT", 301, None, None) in rows
    assert ("delivery_orders", "UPDATE", 301, "CREATED", "ASSIGNED") in rows
    assert (
        await db_session.scalar(
            text("SELECT count(*) FROM courier.audit_log WHERE after_state ? 'recipient_phone'")
        )
        == 0
    )


async def test_status_history_tracks_actual_transitions(
    db_session: AsyncSession, operators: dict[str, int]
) -> None:
    """An update of the same status should produce no history event."""
    async with db_session.begin():
        order_id = await insert_order(db_session)
        await db_session.execute(
            text("UPDATE courier.delivery_orders SET status = 'CREATED' WHERE id = :id"),
            {"id": order_id},
        )
    rows = await db_session.scalars(
        text("SELECT new_status FROM courier.order_status_history ORDER BY id")
    )
    assert list(rows) == ["CREATED"]


async def test_cancellation_after_release_has_its_own_clock(
    db_session: AsyncSession, operators: dict[str, int]
) -> None:
    """A later customer cancellation must not inherit the dispatcher's release time."""
    async with db_session.begin():
        order = await insert_order(db_session)
        ident = await assignment(db_session, order)
        await db_session.execute(
            text("SELECT courier.release_assignment(:o,:a,301,NULL)"), {"o": order, "a": ident}
        )
    async with db_session.begin():
        start = await db_session.scalar(text("SELECT clock_timestamp()"))
        await db_session.execute(text("SELECT courier.cancel_order(:o,101)"), {"o": order})
        end = await db_session.scalar(text("SELECT clock_timestamp()"))
    rows = (
        await db_session.execute(
            text(
                "SELECT new_status,actor_id,changed_at FROM courier.order_status_history "
                "WHERE order_id=:o ORDER BY id DESC LIMIT 2"
            ),
            {"o": order},
        )
    ).all()
    cancelled, released = rows
    assert tuple(cancelled[:2]) == ("CANCELLED", 101)
    assert tuple(released[:2]) == ("CREATED", 301)
    assert released.changed_at < start <= cancelled.changed_at <= end


async def test_deadline_cannot_drift_from_sla(
    db_session: AsyncSession, operators: dict[str, int]
) -> None:
    """Reject arbitrary extensions even before assignment."""
    async with db_session.begin():
        order = await insert_order(db_session)
    with pytest.raises(DBAPIError, match="Deadline"):
        async with db_session.begin():
            await db_session.execute(
                text(
                    "UPDATE courier.delivery_orders SET due_at=due_at+interval '1h' WHERE id=:o"
                ),
                {"o": order},
            )
