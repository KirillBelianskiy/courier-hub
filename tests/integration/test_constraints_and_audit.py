"""Declarative constraints and database automation scenarios."""

import pytest
from sqlalchemy.ext.asyncio import AsyncSession


@pytest.mark.skip(reason="TODO: implement schema migrations and address ownership checks.")
@pytest.mark.asyncio
async def test_reject_invalid_rows(db_session: AsyncSession) -> None:
    """Reject invalid parcel weights and different address owners on direct writes."""
    raise NotImplementedError


@pytest.mark.skip(reason="TODO: implement protect_parcels.")
@pytest.mark.asyncio
async def test_parcel_changes_after_first_assignment_are_rejected(
    db_session: AsyncSession,
) -> None:
    """Reject parcel mutations even after the original courier was unassigned."""
    raise NotImplementedError


@pytest.mark.skip(reason="TODO: implement deferred composition checks.")
@pytest.mark.asyncio
async def test_deferred_composition_checks_final_state(db_session: AsyncSession) -> None:
    """Allow a valid in-transaction replacement but reject a committed empty order."""
    raise NotImplementedError


@pytest.mark.skip(reason="TODO: implement completion and schema migrations.")
@pytest.mark.asyncio
async def test_duplicate_outcome_is_rejected(db_session: AsyncSession) -> None:
    """Reject a second outcome for the same order across different historical assignments."""
    raise NotImplementedError


@pytest.mark.skip(reason="TODO: implement audit triggers.")
@pytest.mark.asyncio
async def test_audit_order_and_assignment_changes(db_session: AsyncSession) -> None:
    """Capture row versions, actor, operations and timestamps for orders and assignments."""
    raise NotImplementedError


@pytest.mark.skip(reason="TODO: implement status history triggers.")
@pytest.mark.asyncio
async def test_status_history_tracks_actual_transitions(db_session: AsyncSession) -> None:
    """Record creation and real state changes without duplicate events for unchanged status."""
    raise NotImplementedError
