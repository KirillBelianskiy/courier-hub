"""Общие типы и настройки моделей HTTP API."""

from decimal import Decimal
from typing import Annotated

from pydantic import BaseModel, BeforeValidator, ConfigDict, Field, StringConstraints


def reject_boolean(value: object) -> object:
    """Отклоняет логические значения, сохраняя поддержку чисел в URL."""
    if isinstance(value, bool):
        raise ValueError("Expected an integer")
    return value


EntityId = Annotated[
    int, Field(gt=0, le=9_223_372_036_854_775_807), BeforeValidator(reject_boolean)
]
Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
Code = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=30)]
WeightKg = Annotated[Decimal, Field(gt=0, max_digits=9, decimal_places=3, allow_inf_nan=False)]
SlaMinutes = Annotated[int, Field(ge=1, le=525_600), BeforeValidator(reject_boolean)]


class RequestModel(BaseModel):
    """Базовая модель запроса, запрещающая неизвестные поля."""

    model_config = ConfigDict(extra="forbid")


class ReadModel(BaseModel):
    """Базовая модель ответа с чтением загруженных атрибутов ORM."""

    model_config = ConfigDict(from_attributes=True)
