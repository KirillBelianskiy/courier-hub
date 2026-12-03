"""Atomic assignment and concurrent reservation scenarios."""

import pytest
from sqlalchemy.ext.asyncio import AsyncEngine


@pytest.mark.skip(reason="TODO: implement the assignment transaction.")
@pytest.mark.asyncio
async def test_assignment_transaction_commits(db_engine: AsyncEngine) -> None:
    """Observe the assignment, status, history and audit together from another connection."""
    raise NotImplementedError


@pytest.mark.skip(reason="TODO: implement the assignment transaction.")
@pytest.mark.asyncio
async def test_assignment_failure_rolls_back(db_engine: AsyncEngine) -> None:
    """Fail after reservation and verify that no assignment, transition or audit row persists."""
    raise NotImplementedError


@pytest.mark.skip(reason="TODO: implement the completion transaction.")
@pytest.mark.asyncio
async def test_completion_failure_rolls_back(db_engine: AsyncEngine) -> None:
    """Fail after staging the terminal result and verify that all related rows are unchanged."""
    raise NotImplementedError


@pytest.mark.skip(reason="TODO: implement concurrent reservation.")
@pytest.mark.asyncio
async def test_two_orders_compete_for_same_courier(db_engine: AsyncEngine) -> None:
    """Use two connections and expect one reservation and one courier conflict."""
    raise NotImplementedError


@pytest.mark.skip(reason="TODO: implement concurrent reservation.")
@pytest.mark.asyncio
async def test_two_couriers_compete_for_same_order(db_engine: AsyncEngine) -> None:
    """Use two connections and expect one reservation and one stale-state conflict."""
    raise NotImplementedError


@pytest.mark.skip(reason="TODO: implement atomic reassignment.")
@pytest.mark.asyncio
async def test_failed_reassign_preserves_original(db_engine: AsyncEngine) -> None:
    """Reject a busy replacement and restore the original assignment and history."""
    raise NotImplementedError
