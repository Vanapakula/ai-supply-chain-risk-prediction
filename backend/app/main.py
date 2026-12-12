"""FastAPI application factory (SDD §backend; NFR-004/006/008)."""

from __future__ import annotations

import logging
import time
from collections.abc import Awaitable, Callable
from typing import Any

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as StarletteHTTPException

from app import schemas
from app.api import alerts, data, entities, system
from app.config import BACKEND_DIR, get_settings
from app.logging_config import configure_logging, new_request_id, request_id_var
from app.security import current_user

log = logging.getLogger("scrisk.http")
FRONTEND_DIST = (BACKEND_DIR.parent / "frontend" / "dist").resolve()
CSP = (
    "default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; "
    "script-src 'self'; connect-src 'self'; font-src 'self' data:; frame-ancestors 'none'; "
    "base-uri 'self'; form-action 'self'"
)
STATUS_CODES = {
    401: "unauthorized",
    403: "forbidden",
    404: "not_found",
    405: "method_not_allowed",
    409: "conflict",
    413: "file_too_large",
    415: "unsupported_file_type",
    422: "validation_error",
    500: "internal_error",
    503: "unavailable",
}


def _error(request: Request, status: int, detail: str, code: str, **extra: object) -> JSONResponse:
    body: dict[str, object] = {
        "detail": detail,
        "code": code,
        "request_id": getattr(request.state, "request_id", ""),
    }
    body.update({k: v for k, v in extra.items() if v is not None})
    return JSONResponse(status_code=status, content=body)


def create_app() -> FastAPI:
    settings = get_settings()
    configure_logging(settings.log_level)
    app = FastAPI(
        title="AI Supply Chain Risk Prediction API (capstone demo)",
        version=system.APP_VERSION,
        description=(
            "Decision-support API over SYNTHETIC data. Recommends flag/escalate/mitigate for human "
            "review; it never places orders, switches suppliers or takes procurement actions."
        ),
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_methods=["GET", "POST", "PATCH"],
        allow_headers=["Content-Type", "X-Demo-User", "X-Request-ID"],
        expose_headers=["X-Request-ID"],
    )

    @app.middleware("http")
    async def request_context(
        request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        rid = new_request_id(request.headers.get("X-Request-ID"))
        request.state.request_id = rid
        token = request_id_var.set(rid)
        start = time.perf_counter()
        try:
            try:
                response = await call_next(request)
            except Exception:
                log.exception(
                    "unhandled error", extra={"method": request.method, "path": request.url.path}
                )
                response = _error(request, 500, "Unexpected server error.", "internal_error")
            duration = round((time.perf_counter() - start) * 1000, 1)
            if settings.app_env != "test":
                log.info(
                    "request",
                    extra={
                        "method": request.method,
                        "path": request.url.path,
                        "status": response.status_code,
                        "duration_ms": duration,
                    },
                )
        finally:
            request_id_var.reset(token)
        response.headers["X-Request-ID"] = rid
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["X-Frame-Options"] = "DENY"
        if not request.url.path.startswith(("/docs", "/redoc")):
            response.headers["Content-Security-Policy"] = CSP
        return response

    @app.exception_handler(StarletteHTTPException)
    async def http_error(request: Request, exc: StarletteHTTPException) -> JSONResponse:
        headers = dict(exc.headers or {})
        code = headers.pop("X-Error-Code", STATUS_CODES.get(exc.status_code, "error"))
        current = headers.pop("X-Current-Version", None)
        resp = _error(
            request,
            exc.status_code,
            str(exc.detail),
            code,
            current_version=int(current) if current else None,
        )
        resp.headers.update(headers)
        return resp

    @app.exception_handler(RequestValidationError)
    async def validation_error(request: Request, exc: RequestValidationError) -> JSONResponse:
        errors = [
            {
                "loc": [str(p) if not isinstance(p, int) else p for p in e.get("loc", ())],
                "msg": str(e.get("msg", "")),
                "type": str(e.get("type", "")),
            }
            for e in exc.errors()
        ]
        return _error(request, 422, "Validation failed.", "validation_error", errors=errors)

    # Every API route validates the persona header (unknown persona → 401, FR-021).
    error_responses: dict[int | str, dict[str, Any]] = {
        401: {"model": schemas.ErrorResponse},
        422: {"model": schemas.ErrorResponse},
    }
    app.include_router(system.ops_router)  # /health and /ready need no persona (FR-022)
    for module in (system, entities, alerts, data):
        app.include_router(
            module.router, dependencies=[Depends(current_user)], responses=error_responses
        )

    if settings.serve_frontend:
        _mount_frontend(app)
    return app


def _mount_frontend(app: FastAPI) -> None:
    assets = FRONTEND_DIST / "assets"
    if assets.is_dir():
        app.mount("/assets", StaticFiles(directory=assets), name="assets")

    @app.api_route("/{full_path:path}", methods=["GET", "HEAD"], include_in_schema=False)
    async def spa(full_path: str) -> Response:
        if full_path.startswith("api/"):
            raise HTTPException(status_code=404, detail="Not found.")
        index = FRONTEND_DIST / "index.html"
        if not index.is_file():
            return JSONResponse(
                {"detail": "Frontend not built. Run `make build`, or use `make dev`."}
            )
        candidate = (FRONTEND_DIST / full_path).resolve()
        if full_path and candidate.is_file() and candidate.is_relative_to(FRONTEND_DIST):
            return FileResponse(candidate)
        return FileResponse(index)


app = create_app()
