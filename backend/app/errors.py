"""Error handling: every error is returned as RFC 9457 problem details."""

import secrets
from http import HTTPStatus
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

PROBLEM_BASE_URL = "https://torquemind.app/problems/"


class ApiError(Exception):
    """An expected error with an HTTP status and a stable machine-readable code."""

    def __init__(
        self, status: int, code: str, title: str, detail: str | None = None
    ) -> None:
        super().__init__(title)
        self.status = status
        self.code = code
        self.title = title
        self.detail = detail


def problem_response(
    request: Request, status: int, code: str, title: str, **extra: Any
) -> JSONResponse:
    """Build an `application/problem+json` response; `None` extras are left out."""
    body = {
        "type": PROBLEM_BASE_URL + code.lower().replace("_", "-"),
        "title": title,
        "status": status,
        "code": code,
        "instance": request.url.path,
        "requestId": secrets.token_hex(8),
    }
    body.update({key: value for key, value in extra.items() if value is not None})
    return JSONResponse(body, status, media_type="application/problem+json")


def register_error_handlers(app: FastAPI) -> None:
    """Turn API, validation, HTTP and unexpected errors into problem details."""

    @app.exception_handler(ApiError)
    async def handle_api_error(request: Request, error: ApiError) -> JSONResponse:
        """Return the error's own status and code."""
        return problem_response(
            request, error.status, error.code, error.title, detail=error.detail
        )

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(
        request: Request, error: RequestValidationError
    ) -> JSONResponse:
        """Return 422 with one entry per invalid field."""
        errors = [
            {
                "field": ".".join(str(part) for part in item["loc"][1:]),
                "message": item["msg"],
                "code": item["type"],
            }
            for item in error.errors()
        ]
        return problem_response(
            request, 422, "VALIDATION_ERROR", "Invalid input", errors=errors
        )

    @app.exception_handler(HTTPException)
    async def handle_http_error(request: Request, error: HTTPException) -> JSONResponse:
        """Map framework errors such as 404 and 405 to their standard names."""
        status = HTTPStatus(error.status_code)
        return problem_response(request, status.value, status.name, status.phrase)

    @app.exception_handler(Exception)
    async def handle_unexpected_error(
        request: Request, error: Exception
    ) -> JSONResponse:
        """Return 500 without exposing the exception message."""
        return problem_response(request, 500, "INTERNAL_ERROR", "Unexpected error")
