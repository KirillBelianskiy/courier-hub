"""Исключения приложения и схемы HTTP-ошибок."""

from pydantic import BaseModel


class DomainError(Exception):
    """Ошибка приложения, которую можно преобразовать в ответ API."""


class ResourceNotFound(DomainError):
    """Ресурс отсутствует или недоступен текущему пользователю."""


class AuthenticationError(DomainError):
    """Недействительные учётные данные или поля токена."""


class AccessDenied(DomainError):
    """У пользователя нет требуемой роли."""


class BusinessRuleViolation(DomainError):
    """Входные данные нарушают бизнес-правило."""


class StateConflict(DomainError):
    """Конфликт состояния ресурса или нарушение уникальности."""


class DatabaseUnavailable(DomainError):
    """Временный сбой инфраструктуры или исчерпание попыток транзакции."""


class ErrorDetail(BaseModel):
    """Код ошибки для клиента API и сообщение для пользователя."""

    code: str
    message: str


class ErrorResponse(BaseModel):
    """Структурированная ошибка в поле detail ответа FastAPI."""

    detail: ErrorDetail


def require_found[T](value: T | None, message: str = "Resource not found") -> T:
    """Возвращает найденную сущность или вызывает исключение ResourceNotFound."""
    if value is None:
        raise ResourceNotFound(message)
    return value
