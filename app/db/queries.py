"""Common query operations shared by the concrete repositories."""

from sqlalchemy import Select, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.sql.elements import SQLColumnExpression

from app.common.enums import SortDirection
from app.common.pagination import PageQuery, RepositoryPage


async def paginate[T](
    session: AsyncSession,
    statement: Select[tuple[T]],
    query: PageQuery,
    *sort_columns: SQLColumnExpression[object],
) -> RepositoryPage[T]:
    """Count filtered rows and load a page using a deterministic sort."""
    count = await session.scalar(
        select(func.count()).select_from(statement.order_by(None).subquery())
    )
    ordering = [
        column.desc() if query.direction == SortDirection.DESC else column.asc()
        for column in sort_columns
    ]
    items = await session.scalars(
        statement.order_by(*ordering).limit(query.limit).offset(query.offset)
    )
    return RepositoryPage(list(items), count or 0)
