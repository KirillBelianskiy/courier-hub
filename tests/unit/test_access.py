"""Application authentication and scoped access scenarios."""

import pytest


@pytest.mark.skip(reason="TODO: implement actor lookup.")
def test_inactive_account_is_rejected() -> None:
    """Reject a valid token when its account was deactivated after issuance."""
    raise NotImplementedError


@pytest.mark.skip(reason="TODO: implement role dependencies.")
def test_customer_cannot_dispatch() -> None:
    """Deny the dispatcher operation to an authenticated customer."""
    raise NotImplementedError


@pytest.mark.skip(reason="TODO: implement order visibility.")
def test_customer_cannot_read_another_order() -> None:
    """Return a hidden-resource error when another customer owns the order."""
    raise NotImplementedError


@pytest.mark.skip(reason="TODO: implement courier-scoped completion.")
def test_courier_cannot_complete_another_assignment() -> None:
    """Reject completion when another courier owns the active assignment."""
    raise NotImplementedError
