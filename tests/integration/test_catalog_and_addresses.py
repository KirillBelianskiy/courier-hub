"""Catalog and address book persistence scenarios."""

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession


@pytest.mark.skip(reason="TODO: implement the catalog API.")
@pytest.mark.asyncio
async def test_catalog_crud(api_client: AsyncClient) -> None:
    """Create, list, read and update zones and service levels as a dispatcher."""
    raise NotImplementedError


@pytest.mark.skip(reason="TODO: implement address revisions.")
@pytest.mark.asyncio
async def test_customer_address_lifecycle(api_client: AsyncClient) -> None:
    """List, read, replace and archive owned addresses while preserving old IDs."""
    raise NotImplementedError


@pytest.mark.skip(reason="TODO: implement immutable address handling.")
@pytest.mark.asyncio
async def test_order_retains_original_addresses(db_session: AsyncSession) -> None:
    """Replace an address revision and verify the existing order still uses the original."""
    raise NotImplementedError
