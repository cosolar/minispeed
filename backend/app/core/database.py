"""数据库连接与会话管理，兼容 SQLite / MySQL。"""

from __future__ import annotations

from collections.abc import Generator

from sqlalchemy import create_engine, event, inspect, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import ensure_dirs, settings

ensure_dirs()


class Base(DeclarativeBase):
    pass


_is_sqlite = settings.database_url.startswith("sqlite")

engine = create_engine(
    settings.database_url,
    echo=settings.debug,
    pool_pre_ping=True,
    future=True,
    connect_args={"check_same_thread": False} if _is_sqlite else {},
)

if _is_sqlite:

    @event.listens_for(engine, "connect")
    def _sqlite_pragma(dbapi_connection, _record):  # pragma: no cover - 驱动层回调
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA journal_mode=WAL")
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.execute("PRAGMA busy_timeout=5000")
        cursor.close()


SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    from app import models  # noqa: F401  注册模型

    Base.metadata.create_all(bind=engine)
    _migrate_legacy_schema()


def _migrate_legacy_schema() -> None:
    """轻量向前兼容：create_all 不会给已有表加列。"""
    inspector = inspect(engine)
    tables = set(inspector.get_table_names())

    def add_columns(table: str, columns: dict[str, str]) -> None:
        if table not in tables:
            return
        existing = {column["name"] for column in inspector.get_columns(table)}
        for name, ddl in columns.items():
            if name in existing:
                continue
            with engine.begin() as connection:
                connection.execute(text(f"ALTER TABLE {table} ADD COLUMN {ddl}"))

    add_columns(
        "share",
        {
            "user_id": "user_id INTEGER NULL",
            "access_level": "access_level VARCHAR(16) DEFAULT 'code'",
            "access_password_hash": "access_password_hash VARCHAR(255) NULL",
            "link_key": "link_key VARCHAR(64) NULL",
            "deleted_at": (
                "deleted_at TIMESTAMP NULL"
                if engine.dialect.name == "postgresql"
                else "deleted_at DATETIME NULL"
            ),
        },
    )
    add_columns(
        "portal_user",
        {
            "storage_quota_mb": "storage_quota_mb INTEGER DEFAULT 0",
            "username": "username VARCHAR(64) NULL",
            "avatar_color": "avatar_color VARCHAR(16) NULL",
            "avatar_url": "avatar_url VARCHAR(255) NULL",
            "is_admin": (
                "is_admin BOOLEAN DEFAULT FALSE"
                if engine.dialect.name == "postgresql"
                else "is_admin BOOLEAN DEFAULT 0"
            ),
            "must_change_password": (
                "must_change_password BOOLEAN DEFAULT FALSE"
                if engine.dialect.name == "postgresql"
                else "must_change_password BOOLEAN DEFAULT 0"
            ),
        },
    )

    if "portal_user" in tables:
        try:
            with engine.begin() as connection:
                connection.execute(
                    text("CREATE UNIQUE INDEX ix_portal_user_username ON portal_user (username)")
                )
        except Exception:  # pragma: no cover - 索引已存在或数据库不支持
            pass

    if "share" in tables:
        try:
            with engine.begin() as connection:
                connection.execute(text("CREATE INDEX ix_share_user_id ON share (user_id)"))
        except Exception:  # pragma: no cover - 索引已存在或数据库不支持
            pass
