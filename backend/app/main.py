"""TexEye AI back-end (FastAPI). Run with:  uvicorn app.main:app --host 0.0.0.0 --port 8000"""
from __future__ import annotations

import logging

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text

from app.access_control.router import auth as auth_router, users as users_router
from app.common_types.api import error_body, ok
from app.common_types.errors import DomainError
from app.config import get_settings
from app.data_access.db import get_engine
from app.inspection_records.router import router as inspection_router
from app.quality_grading.router import router as quality_router
from app.reporting.router import router as reporting_router
from app.roll_inventory.router import router as roll_router

log = logging.getLogger("texeye")
UNSAFE = {"POST", "PUT", "PATCH", "DELETE"}
CSRF_HEADER = "x-texeye-client"


def create_app() -> FastAPI:
    s = get_settings()
    app = FastAPI(title="TexEye AI API", version="0.1.0-phase1",
                  description="Shared back-end for the TexEye AI web and mobile applications (phase 1).")

    app.add_middleware(CORSMiddleware, allow_origins=s.cors_origin_list, allow_credentials=True,
                       allow_methods=["GET", "POST", "PUT"], allow_headers=["Content-Type", "Authorization", CSRF_HEADER])

    @app.middleware("http")
    async def csrf_guard(request: Request, call_next):
        # Cookie-authenticated writes must carry a custom header that a cross-site form cannot send.
        if (request.method in UNSAFE and request.url.path.startswith("/api/")
                and s.session_cookie_name in request.cookies
                and not request.headers.get("authorization")
                and request.headers.get(CSRF_HEADER) != "web"):
            return JSONResponse(error_body("CSRF_CHECK_FAILED", "Request rejected."), status_code=403)
        return await call_next(request)

    @app.exception_handler(DomainError)
    async def domain_error(_: Request, exc: DomainError):
        return JSONResponse(error_body(exc.code, exc.message, exc.details), status_code=exc.status_code)

    @app.exception_handler(RequestValidationError)
    async def validation_error(_: Request, exc: RequestValidationError):
        details = []
        for e in exc.errors():
            loc = [str(p) for p in e.get("loc", []) if p not in ("body", "query", "path")]
            msg = e.get("msg", "Invalid value.").removeprefix("Value error, ")
            details.append({"field": ".".join(loc), "message": msg})
        return JSONResponse(error_body("VALIDATION_ERROR", "Some values are missing or not valid.", details),
                            status_code=422)

    @app.exception_handler(HTTPException)
    async def http_error(_: Request, exc: HTTPException):
        return JSONResponse(error_body("HTTP_ERROR", str(exc.detail)), status_code=exc.status_code)

    @app.exception_handler(Exception)
    async def unexpected(_: Request, exc: Exception):
        log.exception("Unhandled error", exc_info=exc)
        return JSONResponse(error_body("SERVER_ERROR", "Something went wrong on the server. Please try again."),
                            status_code=500)

    @app.get("/api/health", tags=["System"])
    def health():
        with get_engine().connect() as c:
            c.execute(text("SELECT 1"))
        return ok({"status": "ok"})

    @app.get("/api/meta", tags=["System"], summary="Public client settings (no secrets)")
    def meta():
        return ok({"password_min_length": s.password_min_length,
                   "session_idle_minutes": s.session_idle_minutes,
                   "quality_values_confirmed": s.quality_values_confirmed})

    for r in (auth_router, users_router, roll_router, inspection_router, quality_router, reporting_router):
        app.include_router(r)
    _serve_web(app)
    return app


def _serve_web(app: FastAPI) -> None:
    """When TEXEYE_WEB_DIST points at the built web app (the online deployment), serve it from
    the same origin as the API so the session cookie works without CORS."""
    import os
    from pathlib import Path

    from fastapi.responses import FileResponse

    dist = os.environ.get("TEXEYE_WEB_DIST")
    if not dist or not (Path(dist) / "index.html").is_file():
        return
    root = Path(dist).resolve()

    @app.get("/{path:path}", include_in_schema=False)
    def web(path: str):
        if path.startswith("api/"):
            return JSONResponse(error_body("NOT_FOUND", "Not found."), status_code=404)
        f = (root / path).resolve()
        if path and f.is_file() and root in f.parents:
            return FileResponse(f)
        return FileResponse(root / "index.html")


app = create_app()
