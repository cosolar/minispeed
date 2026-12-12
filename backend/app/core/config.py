"""应用配置：全部通过环境变量注入，方便 Docker 部署。"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = Path(os.getenv("MINISPEED_DATA_DIR", str(BASE_DIR / "data"))).resolve()
BLOB_DIR = DATA_DIR / "blobs"
TMP_DIR = DATA_DIR / "tmp"
AVATAR_DIR = DATA_DIR / "avatars"

VERSION = "2027.1.2-beta.1"


def _bool(name: str, default: bool = False) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


def _int(name: str, default: int) -> int:
    raw = os.getenv(name)
    if raw is None or not raw.strip():
        return default
    try:
        return int(raw)
    except ValueError:
        return default


@dataclass
class Settings:
    app_name: str = os.getenv("MINISPEED_APP_NAME", "极简快传")
    version: str = VERSION
    debug: bool = _bool("MINISPEED_DEBUG", False)
    data_dir: Path = DATA_DIR
    blob_dir: Path = BLOB_DIR
    tmp_dir: Path = TMP_DIR
    avatar_dir: Path = AVATAR_DIR

    # 数据库：默认 SQLite，生产可切换 MySQL
    database_url: str = os.getenv(
        "MINISPEED_DATABASE_URL", f"sqlite:///{(DATA_DIR / 'minispeed.db').as_posix()}"
    )

    # 密钥：用于 JWT、提取码 HMAC、文件密钥包裹。生产环境必须显式设置。
    secret_key: str = os.getenv("MINISPEED_SECRET_KEY", "")

    # 首次启动自动创建的管理员
    admin_username: str = os.getenv("MINISPEED_ADMIN_USERNAME", "admin")
    admin_password: str = os.getenv("MINISPEED_ADMIN_PASSWORD", "ChangeMe123!")

    # 反向代理场景下信任 X-Forwarded-For
    trust_proxy: bool = _bool("MINISPEED_TRUST_PROXY", False)
    cors_origins: list[str] = field(
        default_factory=lambda: [
            item.strip()
            for item in os.getenv("MINISPEED_CORS_ORIGINS", "*").split(",")
            if item.strip()
        ]
    )

    access_token_expire_minutes: int = _int("MINISPEED_TOKEN_TTL_MINUTES", 720)
    download_ticket_ttl_seconds: int = _int("MINISPEED_TICKET_TTL_SECONDS", 300)

    max_upload_bytes: int = _int("MINISPEED_MAX_UPLOAD_MB", 10 * 1024) * 1024 * 1024
    chunk_size: int = _int("MINISPEED_CHUNK_MB", 4) * 1024 * 1024
    upload_session_ttl_hours: int = _int("MINISPEED_UPLOAD_SESSION_TTL_HOURS", 24)


settings = Settings()


def ensure_dirs() -> None:
    for path in (settings.data_dir, settings.blob_dir, settings.tmp_dir, settings.avatar_dir):
        path.mkdir(parents=True, exist_ok=True)
