"""Обработчики ошибок приложения и базы данных."""

import logging
from typing import Any

from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import DBAPIError
from sqlalchemy.exc import TimeoutError as DatabaseTimeout

from app.core.exceptions import (
    AccessDenied,
    AuthenticationError,
    BusinessRuleViolation,
    DatabaseUnavailable,
    ErrorDetail,
    ErrorResponse,
    ResourceNotFound,
    StateConflict,
)

logger = logging.getLogger(__name__)
ERROR_DESCRIPTIONS = {
    400: "Business input is invalid.",
    401: "The bearer token or login credentials are missing or invalid.",
    403: "This operation is unavailable to the caller's role.",
    404: "The resource is absent or invisible to the caller.",
    409: "The operation conflicts with a uniqueness rule or the current state.",
    500: "An unexpected internal error occurred.",
    503: "The database is temporarily unavailable.",
}

DOMAIN_ERRORS: dict[type[Exception], tuple[int, str]] = {
    BusinessRuleViolation: (400, "business_rule_violation"),
    AuthenticationError: (401, "invalid_credentials"),
    AccessDenied: (403, "access_denied"),
    ResourceNotFound: (404, "resource_not_found"),
    StateConflict: (409, "state_conflict"),
    DatabaseUnavailable: (503, "database_unavailable"),
}

SQL_ERRORS = {
    "CH400": (400, "business_rule_violation"),
    "23514": (400, "business_rule_violation"),
    "CH403": (403, "access_denied"),
    "CH404": (404, "resource_not_found"),
    "23503": (404, "resource_not_found"),
    "CH409": (409, "state_conflict"),
    "23505": (409, "state_conflict"),
    "40001": (503, "retryable_transaction"),
    "40P01": (503, "retryable_transaction"),
    "55P03": (503, "retryable_transaction"),
}


def error_responses(*codes: int) -> dict[int | str, dict[str, Any]]:
    """Описывает ошибки API, сохраняя стандартную схему ошибок валидации FastAPI."""
    responses: dict[int | str, dict[str, Any]] = {
        code: {"model": ErrorResponse, "description": ERROR_DESCRIPTIONS[code]} for code in codes
    }
    if 401 in responses:
        responses[401]["headers"] = {
            "WWW-Authenticate": {
                "description": "Authentication scheme",
                "schema": {"type": "string"},
            }
        }
    return responses


def error_response(status: int, code: str, message: str) -> JSONResponse:
    """Формирует публичный ответ и при необходимости добавляет WWW-Authenticate."""
    body = ErrorResponse(detail=ErrorDetail(code=code, message=message))
    headers = {"WWW-Authenticate": "Bearer"} if status == 401 else None
    return JSONResponse(status_code=status, content=body.model_dump(mode="json"), headers=headers)


async def handle_domain_error(request: Request, exc: Exception) -> JSONResponse:
    """Преобразует ожидаемую ошибку приложения в HTTP-ответ."""
    status, code = DOMAIN_ERRORS.get(type(exc), (500, "internal_error"))
    return error_response(status, code, str(exc) if status < 500 else ERROR_DESCRIPTIONS[status])


async def handle_database_error(request: Request, exc: Exception) -> JSONResponse:
    """Преобразует ошибки по SQLSTATE без раскрытия SQL и значений строк."""
    sqlstate = getattr(exc.orig, "sqlstate", None) if isinstance(exc, DBAPIError) else None
    if sqlstate in SQL_ERRORS:
        status, code = SQL_ERRORS[sqlstate]
    elif (
        isinstance(exc, DatabaseTimeout | OSError)
        or (isinstance(exc, DBAPIError) and exc.connection_invalidated)
        or (sqlstate and sqlstate.startswith("08"))
        or sqlstate in {"57P01", "57P02", "57P03", "53300"}
    ):
        status, code = 503, "database_unavailable"
    else:
        logger.error("Unhandled database failure for %s (SQLSTATE %s)", request.url.path, sqlstate)
        status, code = 500, "internal_error"
    return error_response(status, code, ERROR_DESCRIPTIONS[status])


async def handle_unexpected_error(request: Request, exc: Exception) -> JSONResponse:
    """Возвращает стандартный ответ при неожиданном сбое приложения."""
    logger.error("Unhandled %s on %s", type(exc).__name__, request.url.path)
    return error_response(500, "internal_error", ERROR_DESCRIPTIONS[500])


async def handle_invalid_request(request: Request, exc: Exception) -> JSONResponse:
    """Возвращает ошибки полей без исходных значений и учётных данных."""
    if not isinstance(exc, RequestValidationError):
        return await handle_unexpected_error(request, exc)
    detail = [
        {key: issue[key] for key in ("loc", "msg", "type") if key in issue}
        for issue in exc.errors()
    ]
    return JSONResponse(status_code=422, content={"detail": detail})
