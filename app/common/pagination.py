"""Пагинация и стабильная сортировка списков."""

from dataclasses import dataclass
from typing import Annotated

from pydantic import BaseModel, Field

from app.common.enums import SortDirection
from app.common.schemas import RequestModel


class PageQuery(RequestModel):
    """Параметры размера страницы и направления сортировки."""

    limit: Annotated[int, Field(ge=1, le=100, description="Размер страницы")] = 25
    offset: Annotated[
        int, Field(ge=0, le=2_147_483_647, description="Сколько строк пропустить")
    ] = 0
    direction: SortDirection = Field(
        default=SortDirection.ASC, description="Направление сортировки"
    )


class Page[T](BaseModel):
    """Страница результатов и общее количество записей после фильтрации."""

    items: list[T]
    total: int
    limit: int
    offset: int


@dataclass(slots=True)
class RepositoryPage[T]:
    """Страница записей ORM и их общее количество до преобразования в ответ API."""

    items: list[T]
    total: int


def project_page[T: BaseModel, M](
    page: RepositoryPage[M], model: type[T], query: PageQuery
) -> Page[T]:
    """Преобразует страницу записей ORM в модели ответа API."""
    return Page(
        items=[model.model_validate(item) for item in page.items],
        total=page.total,
        limit=query.limit,
        offset=query.offset,
    )
