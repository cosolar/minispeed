"""极简快传 · FastAPI 应用入口。"""

from __future__ import annotations

import logging
import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import inspect, select, text
from sqlalchemy.orm import Session
from starlette.middleware.base import BaseHTTPMiddleware

from app.api import admin, public, user
from app.core.config import ensure_dirs, settings
from app.core.database import SessionLocal, engine, init_db
from app.core.security import hash_password
from app.models import PortalUser, utcnow
from app.services.scheduler import shutdown_scheduler, start_scheduler
from app.services.settings import get_settings

logging.basicConfig(
    level=logging.DEBUG if settings.debug else logging.INFO,
    format="%(asctime)s | %(levelname)-7s | %(name)s | %(message)s",
)
logger = logging.getLogger("minispeed")


def _legacy_admin(db: Session) -> tuple[str, str, bool] | None:
    """旧版独立管理员表（admin_user）：仅在首次迁移时读取凭据。"""
    if "admin_user" not in set(inspect(engine).get_table_names()):
        return None
    row = db.execute(
        text(
            "SELECT username, password_hash, must_change_password FROM admin_user ORDER BY id LIMIT 1"
        )
    ).first()
    if row is None:
        return None
    return str(row[0]), str(row[1]), bool(row[2])


def ensure_admin_account(db: Session) -> None:
    """统一身份：管理员就是一个带 is_admin 标记的门户账号，可正常使用门户全部功能。"""
    admin = db.scalar(select(PortalUser).where(PortalUser.is_admin.is_(True)))
    if admin is not None:
        return

    username = settings.admin_username
    existing = db.scalar(select(PortalUser).where(PortalUser.username == username))
    if existing is not None:
        existing.is_admin = True
        db.commit()
        logger.warning("已将门户账号 %s 标记为管理员", username)
        return

    legacy = _legacy_admin(db)
    if legacy:
        username, password_hash, must_change = legacy
    else:
        password_hash = hash_password(settings.admin_password)
        must_change = settings.admin_password == "ChangeMe123!"

    db.add(
        PortalUser(
            email=f"{username}@minispeed.local",
            username=username,
            nickname=username,
            password_hash=password_hash,
            is_admin=True,
            must_change_password=must_change,
            email_verified_at=utcnow(),
        )
    )
    db.commit()
    logger.warning(
        "已创建管理员账号 %s，可直接在前台登录页用「用户名 + 密码」登录，登录后多出「后台管理」入口",
        username,
    )


def bootstrap() -> None:
    """初始化数据库、默认管理员与定时任务。"""
    ensure_dirs()
    init_db()
    db = SessionLocal()
    try:
        ensure_admin_account(db)
        cfg = get_settings(db)
        if cfg.get("cleanup_enabled", True):
            start_scheduler(int(cfg.get("cleanup_interval_minutes", 30)))
    finally:
        db.close()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    bootstrap()
    yield
    shutdown_scheduler()


app = FastAPI(
    title="极简快传 API",
    version=settings.version,
    docs_url="/api/docs" if settings.debug else None,
    redoc_url=None,
    openapi_url="/api/openapi.json" if settings.debug else None,
    lifespan=lifespan,
)

app.add_middleware(GZipMiddleware, minimum_size=1024)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins or ["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["Content-Disposition", "X-Checksum-SHA256"],
)


class SecurityHeaders(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        response.headers.setdefault(
            "Permissions-Policy", "geolocation=(), microphone=(), camera=()"
        )
        if request.url.path.startswith("/api/"):
            response.headers.setdefault("Cache-Control", "no-store")
        return response


app.add_middleware(SecurityHeaders)
app.include_router(public.router)
app.include_router(user.auth_router)
app.include_router(user.user_router)
app.include_router(admin.auth_router)
app.include_router(admin.router)


@app.exception_handler(Exception)
async def unhandled_exception(request: Request, exc: Exception):
    logger.exception("未处理异常 %s %s", request.method, request.url.path)
    return JSONResponse(status_code=500, content={"detail": "服务器内部错误，请稍后重试"})


# --------------------------------------------------------------------------
# 可选：由后端直接托管前端构建产物（单容器部署）
# --------------------------------------------------------------------------
_dist = Path(
    os.getenv(
        "MINISPEED_FRONTEND_DIST", str(Path(__file__).resolve().parents[2] / "frontend" / "dist")
    )
)
if _dist.is_dir():
    assets = _dist / "assets"
    if assets.is_dir():
        app.mount("/assets", StaticFiles(directory=assets), name="assets")

    @app.get("/{full_path:path}", include_in_schema=False)
    async def spa(full_path: str):
        if full_path.startswith("api/"):
            return JSONResponse(status_code=404, content={"detail": "接口不存在"})
        candidate = (_dist / full_path).resolve()
        if full_path and candidate.is_file() and str(candidate).startswith(str(_dist.resolve())):
            return FileResponse(candidate)
        return FileResponse(_dist / "index.html")
