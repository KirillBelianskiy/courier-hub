"""Асинхронные сессии PostgreSQL с правами прикладной роли."""

from collections.abc import AsyncIterator
from typing import Annotated

from fastapi import Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.exceptions import DatabaseUnavailable


async def get_session(request: Request) -> AsyncIterator[AsyncSession]:
    """Выдаёт сессию на запрос. Границы транзакций задают сервисы."""
    factory: async_sessionmaker[AsyncSession] | None = getattr(
        request.app.state, "session_factory", None
    )
    if factory is None:
        raise DatabaseUnavailable("Database connection is not configured")
    async with factory() as session:
        yield session


SessionDep = Annotated[AsyncSession, Depends(get_session)]
