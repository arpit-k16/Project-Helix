from __future__ import annotations

from http import HTTPStatus
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.domain.exceptions import (
    ConflictException,
    DomainException,
    ValidationException,
)
from app.middleware.request_context import request_id_context


class AppError(Exception):
    def __init__(
        self,
        *,
        status_code: int,
        code: str,
        message: str,
        details: dict[str, Any] | None = None,
    ) -> None:
        self.status_code = status_code
        self.code = code
        self.message = message
        self.details = details or {}


class ConflictError(AppError):
    def __init__(self, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__(
            status_code=HTTPStatus.CONFLICT,
            code="conflict",
            message=message,
            details=details,
        )


class AuthenticationError(AppError):
    def __init__(self, message: str = "Authentication failed") -> None:
        super().__init__(status_code=HTTPStatus.UNAUTHORIZED, code="unauthorized", message=message)


class AuthorizationError(AppError):
    def __init__(self, message: str = "Insufficient permissions") -> None:
        super().__init__(status_code=HTTPStatus.FORBIDDEN, code="forbidden", message=message)


def error_payload(code: str, message: str, details: Any | None = None) -> dict[str, Any]:
    return {
        "error": {
            "code": code,
            "message": message,
            "details": details or {},
            "request_id": request_id_context.get(),
        }
    }


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(DomainException)
    async def domain_error_handler(_: Request, exc: DomainException) -> JSONResponse:
        if isinstance(exc, ValidationException):
            status_code = HTTPStatus.UNPROCESSABLE_ENTITY
        elif isinstance(exc, ConflictException):
            status_code = HTTPStatus.CONFLICT
        elif exc.code.endswith("_not_found"):
            status_code = HTTPStatus.NOT_FOUND
        else:
            status_code = HTTPStatus.BAD_REQUEST
        return JSONResponse(
            status_code=status_code,
            content=error_payload(exc.code, exc.message),
        )

    @app.exception_handler(AppError)
    async def app_error_handler(_: Request, exc: AppError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content=error_payload(exc.code, exc.message, exc.details),
        )

    @app.exception_handler(StarletteHTTPException)
    async def http_error_handler(_: Request, exc: StarletteHTTPException) -> JSONResponse:
        phrase = HTTPStatus(exc.status_code).phrase if exc.status_code in HTTPStatus else "HTTP Error"
        message = str(exc.detail) if exc.detail else phrase
        return JSONResponse(
            status_code=exc.status_code,
            content=error_payload("http_error", message),
            headers=getattr(exc, "headers", None),
        )

    @app.exception_handler(RequestValidationError)
    async def validation_error_handler(_: Request, exc: RequestValidationError) -> JSONResponse:
        return JSONResponse(
            status_code=HTTPStatus.UNPROCESSABLE_ENTITY,
            content=error_payload("validation_error", "Request validation failed", exc.errors()),
        )
