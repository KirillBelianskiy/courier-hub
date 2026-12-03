"""Reusable OpenAPI error responses and the scaffold's HTTP 501 handler."""

from typing import Any

from fastapi import Request
from fastapi.responses import JSONResponse

from app.core.exceptions import ErrorDetail, ErrorResponse

ERROR_DESCRIPTIONS = {
    400: "Business input is invalid.",
    401: "The bearer token or login credentials are missing or invalid.",
    403: "This operation is unavailable to the caller's role.",
    404: "The resource is absent or invisible to the caller.",
    409: "The operation conflicts with a uniqueness rule or the current state.",
    500: "An unexpected internal error occurred.",
    501: "The operation is declared in the scaffold and awaits implementation.",
    503: "The database is temporarily unavailable or a transaction retry was exhausted.",
}


def error_responses(*codes: int) -> dict[int | str, dict[str, Any]]:
    """Declare structured errors while leaving FastAPI's input error schema intact."""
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


async def handle_unimplemented(request: Request, exc: Exception) -> JSONResponse:
    """Return the documented response for an unimplemented operation."""
    body = ErrorResponse(
        detail=ErrorDetail(code="not_implemented", message="This operation is not implemented.")
    )
    return JSONResponse(status_code=501, content=body.model_dump(mode="json"))
