"""Order validation and status transition scenarios."""

import pytest


@pytest.mark.skip(reason="TODO: implement order composition validation.")
def test_require_parcels() -> None:
    """Reject a staged order without any parcels at validation or commit."""
    raise NotImplementedError


@pytest.mark.skip(reason="TODO: implement order composition validation.")
def test_reject_overweight_order() -> None:
    """Reject a total above the service limit and accept exactly the limit."""
    raise NotImplementedError


@pytest.mark.skip(reason="TODO: implement the PostgreSQL transition contract.")
def test_allowed_status_transitions() -> None:
    """Accept each edge in the documented state graph with valid related rows."""
    raise NotImplementedError


@pytest.mark.skip(reason="TODO: implement the PostgreSQL transition contract.")
def test_terminal_status_is_immutable() -> None:
    """Reject every transition out of DELIVERED, FAILED or CANCELLED."""
    raise NotImplementedError


@pytest.mark.skip(reason="TODO: implement terminal delivery handling.")
def test_reject_failure_without_return() -> None:
    """Require return confirmation before invoking the failure operation."""
    raise NotImplementedError
