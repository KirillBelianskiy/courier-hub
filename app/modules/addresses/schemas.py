"""Схемы запросов и ответов адресной книги."""

from typing import Annotated, Literal

from pydantic import AwareDatetime, StringConstraints

from app.common.pagination import PageQuery
from app.common.schemas import EntityId, ReadModel, RequestModel

Street = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
AddressPart = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=30)]
Label = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]


class AddressFields(RequestModel):
    """Поля адреса и идентификатор его зоны."""

    zone_id: EntityId
    street: Street
    building: AddressPart
    unit: AddressPart | None = None
    label: Label | None = None


class AddressCreate(AddressFields):
    """Данные для добавления адреса в адресную книгу клиента."""


class AddressUpdate(AddressFields):
    """Новые данные для замены версии адреса."""


class AddressRead(ReadModel):
    """Версия адреса и время её архивации."""

    id: EntityId
    customer_id: EntityId
    zone_id: EntityId
    street: str
    building: str
    unit: str | None
    label: str | None
    created_at: AwareDatetime
    archived_at: AwareDatetime | None


class AddressQuery(PageQuery):
    """Фильтры актуальных и архивных адресов клиента."""

    zone_id: EntityId | None = None
    include_archived: bool = False
    sort: Literal["id", "created_at", "street"] = "id"
