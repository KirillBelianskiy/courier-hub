"""Open request-scoped async sessions for the application database role."""

from collections.abc import AsyncIterator
from typing import Annotated

from fastapi import Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker


async def get_session(request: Request) -> AsyncIterator[AsyncSession]:
    """Yield one request session and let services own transaction boundaries."""
    factory: async_sessionmaker[AsyncSession] | None = request.app.state.session_factory
    if factory is None:
        raise NotImplementedError
    async with factory() as session:
        yield session


SessionDep = Annotated[AsyncSession, Depends(get_session)]
