from uuid import UUID, uuid4

from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.core.config import settings


def _apply_security_headers(request: Request, resp: Response) -> None:
    resp.headers.setdefault("X-Content-Type-Options", "nosniff")
    resp.headers.setdefault("X-Frame-Options", "DENY")
    resp.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    resp.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
    if request.url.path.startswith(("/docs", "/redoc", "/openapi.json")):
        resp.headers.setdefault(
            "Content-Security-Policy",
            "default-src 'self' https://cdn.jsdelivr.net data:; style-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; script-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; frame-ancestors 'none'",
        )
    else:
        resp.headers.setdefault("Content-Security-Policy", "default-src 'none'; frame-ancestors 'none'")
    if settings.COOKIE_SECURE:
        resp.headers.setdefault("Strict-Transport-Security", "max-age=63072000; includeSubDomains")


class DomainError(HTTPException):
    def __init__(self, code: str, message: str, status_code: int = 409) -> None:
        self.code = code
        super().__init__(status_code, detail={"code": code, "message": message})


def register_errors(app: FastAPI) -> None:
    @app.middleware("http")
    async def request_id(request: Request, call_next):  # type: ignore[no-untyped-def]
        try:
            correlation = UUID(request.headers.get("X-Request-ID", ""))
        except ValueError:
            correlation = uuid4()
        request.state.request_id = correlation
        resp = await call_next(request)
        resp.headers["X-Request-ID"] = str(correlation)
        resp.headers["Cache-Control"] = "no-store"
        _apply_security_headers(request, resp)
        return resp

    def response(request: Request, code: str, message: str, status: int) -> JSONResponse:
        corr = str(getattr(request.state, "request_id", uuid4()))
        resp = JSONResponse(status_code=status, content={
            "error": {"code": code, "message": message, "details": []},
            "request_id": corr,
        })
        resp.headers["X-Request-ID"] = corr
        resp.headers["Cache-Control"] = "no-store"
        _apply_security_headers(request, resp)
        return resp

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
