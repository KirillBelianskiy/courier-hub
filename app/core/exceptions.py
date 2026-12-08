"""Domain exception contracts and HTTP error response schema."""

from pydantic import BaseModel


class DomainError(Exception):
    """Describe a domain or persistence failure suitable for API translation."""


class ResourceNotFound(DomainError):
    """Indicate that the requested resource is absent or hidden by ownership rules."""


class AuthenticationError(DomainError):
    """Indicate invalid credentials or invalid authentication claims."""


class AccessDenied(DomainError):
    """Indicate that the actor lacks the required application role."""


class BusinessRuleViolation(DomainError):
    """Indicate an invalid business input such as weight or missing return confirmation."""


class StateConflict(DomainError):
    """Indicate a conflicting resource state or uniqueness violation."""


class DatabaseUnavailable(DomainError):
    """Indicate transient infrastructure failure or an exhausted transaction retry."""


class ErrorDetail(BaseModel):
    """Carry a stable machine code and a human-readable error message."""

    code: str
    message: str


class ErrorResponse(BaseModel):
    """Expose a structured error through the FastAPI detail field."""

    detail: ErrorDetail


def require_found[T](value: T | None, message: str = "Resource not found") -> T:
    """Unwrap an optional entity or raise its public not-found error."""
    if value is None:
        raise ResourceNotFound(message)
    return value
