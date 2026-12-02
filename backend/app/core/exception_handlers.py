
import logging

from fastapi import HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse


logger = logging.getLogger(__name__)


def error_response(
    status_code: int,
    code: str,
    message: str,
    details=None,
    headers=None,
) -> JSONResponse:
    """
    Return a consistent API error response.
    """

    return JSONResponse(
        status_code=status_code,
        content={
            "error": {
                "code": code,
                "message": message,
                "details": details,
            }
        },
        headers=headers,
    )


async def http_exception_handler(
    request: Request,
    exc: HTTPException,
) -> JSONResponse:
    """
    Handle expected HTTP errors.
    """

    error_codes = {
        400: "BAD_REQUEST",
        404: "NOT_FOUND",
        422: "VALIDATION_ERROR",
        429: "TOO_MANY_REQUESTS",
        503: "SERVICE_UNAVAILABLE",
    }

    code = error_codes.get(
        exc.status_code,
        "HTTP_ERROR",
    )

    details = None

    if isinstance(exc.detail, dict):
        message = exc.detail.get(
            "message",
            "Request failed.",
        )

        details = {
            key: value
            for key, value in exc.detail.items()
            if key != "message"
        }

    else:
        message = str(exc.detail)

    return error_response(
        status_code=exc.status_code,
        code=code,
        message=message,
        details=details,
        headers=exc.headers,
    )


async def validation_exception_handler(
    request: Request,
    exc: RequestValidationError,
) -> JSONResponse:
    """
    Handle invalid request data.
    """

    errors = []

    for error in exc.errors():
        errors.append({
            "field": ".".join(
                str(part)
                for part in error["loc"]
            ),
            "message": error["msg"],
            "type": error["type"],
        })

    return error_response(
        status_code=422,
        code="VALIDATION_ERROR",
        message="Request validation failed.",
        details=errors,
    )


async def unexpected_exception_handler(
    request: Request,
    exc: Exception,
) -> JSONResponse:
    """
    Handle unexpected application errors.

    Log full details on the server without
    exposing internal information to clients.
    """

    logger.error(
        "Unhandled exception: %s %s",
        request.method,
        request.url.path,
        exc_info=(
            type(exc),
            exc,
            exc.__traceback__,
        ),
    )

    return error_response(
        status_code=500,
        code="INTERNAL_SERVER_ERROR",
        message="An unexpected server error occurred.",
    )
