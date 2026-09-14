from uuid import UUID, uuid4

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError
from starlette.exceptions import HTTPException as StarletteHTTPException


class DomainError(HTTPException):
    def __init__(self, code: str, message: str, status_code: int = 409) -> None:
        super().__init__(status_code, detail={"code": code, "message": message})


def register_errors(app: FastAPI) -> None:
    @app.middleware("http")
    async def request_id(request: Request, call_next):  # type: ignore[no-untyped-def]
        try:
            correlation = UUID(request.headers.get("X-Request-ID", ""))
        except ValueError:
            correlation = uuid4()
        request.state.request_id = correlation
        response = await call_next(request)
        response.headers["X-Request-ID"] = str(correlation)
        response.headers["Cache-Control"] = "no-store"
        return response

    def response(request: Request, code: str, message: str, status: int) -> JSONResponse:
        return JSONResponse(status_code=status, content={
            "error": {"code": code, "message": message, "details": []},
            "request_id": str(getattr(request.state, "request_id", uuid4())),
        })

    @app.exception_handler(StarletteHTTPException)
    async def http_error(request: Request, exc: StarletteHTTPException) -> JSONResponse:
        detail = exc.detail
        if isinstance(detail, dict) and "code" in detail:
            return response(request, detail["code"], detail["message"], exc.status_code)
        return response(request, f"HTTP_{exc.status_code}", str(detail), exc.status_code)

    @app.exception_handler(RequestValidationError)
    async def validation_error(request: Request, exc: RequestValidationError) -> JSONResponse:
        # Do not echo submitted passwords, clinical text, or raw inputs.
        return response(request, "VALIDATION_ERROR", "Invalid request fields", 422)

    @app.exception_handler(IntegrityError)
    async def integrity_error(request: Request, exc: IntegrityError) -> JSONResponse:
        return response(request, "CONFLICT", "A unique or relational constraint was violated", 409)

    @app.exception_handler(Exception)
    async def internal_error(request: Request, exc: Exception) -> JSONResponse:
        return response(request, "INTERNAL_ERROR", "The request could not be completed", 500)
