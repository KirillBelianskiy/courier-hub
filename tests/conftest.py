"""Shared declarations for HTTP and PostgreSQL fixtures."""

from collections.abc import AsyncIterator

import pytest_asyncio
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession


@pytest_asyncio.fixture
async def db_engine() -> AsyncIterator[AsyncEngine]:
    """Provide an isolated PostgreSQL engine with the implemented migrations applied."""
    raise NotImplementedError


@pytest_asyncio.fixture
async def db_session(db_engine: AsyncEngine) -> AsyncIterator[AsyncSession]:
    """Provide an independent async session for each persistence test."""
    raise NotImplementedError


@pytest_asyncio.fixture
async def api_client(db_engine: AsyncEngine) -> AsyncIterator[AsyncClient]:
    """Provide an ASGI client configured to use the test database."""
    raise NotImplementedError
