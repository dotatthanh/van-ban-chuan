"""Khởi tạo ứng dụng FastAPI."""
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException
from starlette.middleware.sessions import SessionMiddleware

from . import auth, config, routes_admin, routes_public
from .db import Store
from .web import page


def create_app(data_dir: Path | None = None) -> FastAPI:
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
    store = Store(data_dir or config.default_data_dir())
    if store.get_admin() is None:
        auth.seed_admin(store)
    if not store.list_areas():
        store.seed_areas(config.AREAS)
    app.state.store = store
    app.state.limiter = auth.LoginLimiter()
    app.add_middleware(
        SessionMiddleware,
        secret_key=store.secret_key(),
        session_cookie="mi_an_lien",
        max_age=8 * 3600,
        same_site="strict",
    )

    @app.middleware("http")
    async def security_headers(request: Request, call_next):
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        # Mọi tài nguyên đều lấy từ chính máy chủ (chạy offline).
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:"
        )
        return response

    @app.exception_handler(HTTPException)
    async def http_error(request: Request, exc: HTTPException):
        if exc.status_code == 303:
            return JSONResponse(None, status_code=303, headers=exc.headers)
        if request.url.path.endswith("/tao"):
            return JSONResponse({"detail": exc.detail}, status_code=exc.status_code)
        message = "Không tìm thấy trang." if exc.detail == "Not Found" else exc.detail
        return page(request, "error.html", exc.status_code, message=message)

    app.mount("/static", StaticFiles(directory=str(config.APP_DIR / "static")), name="static")
    app.include_router(routes_public.router)
    app.include_router(routes_admin.router)
    return app
