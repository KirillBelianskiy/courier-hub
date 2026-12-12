"""Collection pagination and stable sorting contracts."""

from dataclasses import dataclass
from typing import Annotated

from pydantic import BaseModel, Field

from app.common.enums import SortDirection
from app.common.schemas import RequestModel


class PageQuery(RequestModel):
    """Limit collection responses and allow an explicit sort direction."""

    limit: Annotated[int, Field(ge=1, le=100, description="Размер страницы")] = 25
    offset: Annotated[
        int, Field(ge=0, le=2_147_483_647, description="Сколько строк пропустить")
    ] = 0
    direction: SortDirection = Field(
        default=SortDirection.ASC, description="Направление сортировки"
    )


class Page[T](BaseModel):
    """Return one page and the total size of the filtered collection."""

    items: list[T]
    total: int
    limit: int
    offset: int


@dataclass(slots=True)
class RepositoryPage[T]:
    """Carry filtered ORM records and their total before API projection."""

    items: list[T]
    total: int


def project_page[T: BaseModel, M](
    page: RepositoryPage[M], model: type[T], query: PageQuery
) -> Page[T]:
    """Project one page of loaded ORM rows into public response models."""
    return Page(
        items=[model.model_validate(item) for item in page.items],
        total=page.total,
        limit=query.limit,
        offset=query.offset,
    )
