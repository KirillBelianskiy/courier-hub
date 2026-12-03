"""End-to-end order and delivery scenarios."""

import pytest
from httpx import AsyncClient


@pytest.mark.skip(reason="TODO: implement order creation.")
@pytest.mark.asyncio
async def test_create_order_and_parcels(api_client: AsyncClient) -> None:
    """Submit an order with valid addresses and two parcels and read both back in order."""
    raise NotImplementedError


@pytest.mark.skip(reason="TODO: implement assignment handling.")
@pytest.mark.asyncio
async def test_assign_courier(api_client: AsyncClient) -> None:
    """Assign a courier covering both zones and observe ASSIGNED and active work."""
    raise NotImplementedError


@pytest.mark.skip(reason="TODO: implement courier operations.")
@pytest.mark.asyncio
async def test_pickup_and_complete(api_client: AsyncClient) -> None:
    """Pick up an order and complete it with a successful outcome and a closed assignment."""
    raise NotImplementedError


@pytest.mark.skip(reason="TODO: implement terminal failure handling.")
@pytest.mark.asyncio
async def test_fail_only_after_return(api_client: AsyncClient) -> None:
    """Keep the order in transit until the courier confirms return and records failure."""
    raise NotImplementedError


@pytest.mark.skip(reason="TODO: implement cancellation.")
@pytest.mark.asyncio
async def test_cancel_before_pickup(api_client: AsyncClient) -> None:
    """Cancel an assigned order before pickup and release its courier."""
    raise NotImplementedError


@pytest.mark.skip(reason="TODO: implement cancellation policy.")
@pytest.mark.asyncio
async def test_reject_cancel_after_pickup(api_client: AsyncClient) -> None:
    """Reject cancellation after pickup and preserve the current assignment."""
    raise NotImplementedError
