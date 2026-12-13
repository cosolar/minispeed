"""系统设置：存放于数据库，带内存缓存，可在后台热更新。"""

from __future__ import annotations

import json
import threading
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings as app_config
from app.core.security import encrypt_secret, hash_password, verify_password
from app.models import Setting

DEFAULTS: dict[str, Any] = {
    "site_name": "极简快传",
    "site_subtitle": "简单 · 快速 · 安全的文件 / 文本传输工具",
    "site_description": "无需注册，输入提取码即可取件。文件加密落盘，到期自动销毁。",
    "announcement": "",
    "max_file_size_mb": max(1, app_config.max_upload_bytes // (1024 * 1024)),
    "folder_max_files": 100,
    "default_expire_hours": 24,
    "max_expire_hours": 720,
    "allow_permanent": True,
    "default_max_downloads": 0,
    "max_downloads_limit": 100,
    "allow_text": True,
    "text_max_chars": 20000,
    "allow_guest_upload": True,
    "upload_password_hash": "",
    "upload_rate_limit": 30,
    "pickup_max_attempts": 8,
    "pickup_lock_minutes": 15,
    "storage_quota_gb": 100,
    "cleanup_enabled": True,
    "cleanup_interval_minutes": 30,
    "record_retention_days": 30,
    "audit_retention_days": 90,
    # 前台用户注册与邮件
    "allow_registration": False,
    "email_code_ttl_minutes": 10,
    "smtp_enabled": False,
    "smtp_host": "",
    "smtp_port": 465,
    "smtp_username": "",
    "smtp_password_enc": "",
    "smtp_from_name": "",
    "smtp_from_email": "",
    "smtp_security": "ssl",
    # 门户外观与分享选项
    "expire_presets": "1,24,72,168,720,0",
    "portal_width_mode": "fixed",
    "portal_width_px": 1200,
    "glass_blur": 26,
    "glass_opacity": 56,
    "glass_saturation": 175,
    "portal_theme": "teal",
    "hero_bg_teal": "/hero-bg.webp",
    "hero_bg_ocean": "/themes/ocean.webp",
    "hero_bg_sunset": "/themes/sunset.webp",
    "hero_bg_violet": "/themes/violet.webp",
    "hero_bg_sakura": "/themes/sakura.webp",
    # 提取码与文件安全
    "pickup_code_type": "alnum",
    "blocked_extensions": "exe,bat,cmd,com,scr,msi,ps1,vbs,jar,dll,apk,sh",
    "allowed_extensions": "",
    "default_user_quota_mb": 0,
    "recycle_retention_days": 7,
}

SENSITIVE_KEYS = {"upload_password_hash", "smtp_password_enc"}


class SettingsStore:
    def __init__(self) -> None:
        self._cache: dict[str, Any] | None = None
        self._lock = threading.Lock()

    def load(self, db: Session) -> dict[str, Any]:
        with self._lock:
            if self._cache is not None:
                return dict(self._cache)
            values = dict(DEFAULTS)
            for row in db.scalars(select(Setting)):
                try:
                    values[row.key] = json.loads(row.value)
                except json.JSONDecodeError:
                    values[row.key] = row.value
            self._cache = values
            return dict(values)

    def invalidate(self) -> None:
        with self._lock:
            self._cache = None

    def update(self, db: Session, payload: dict[str, Any]) -> dict[str, Any]:
        current = self.load(db)
        # 上传口令单独处理：空字符串表示关闭口令
        if "upload_password" in payload:
            raw = payload.pop("upload_password")
            payload["upload_password_hash"] = hash_password(raw) if raw else ""
        # SMTP 密码可回填为空，空值表示保持原密码
        if "smtp_password" in payload:
            raw = payload.pop("smtp_password")
            if raw:
                payload["smtp_password_enc"] = encrypt_secret(str(raw))

        for key, value in payload.items():
            if key not in DEFAULTS:
                continue
            value = _coerce(key, value)
            current[key] = value
            row = db.get(Setting, key)
            if row is None:
                db.add(Setting(key=key, value=json.dumps(value, ensure_ascii=False)))
            else:
                row.value = json.dumps(value, ensure_ascii=False)
        db.commit()
        self.invalidate()
        return self.load(db)


settings_store = SettingsStore()


def _coerce(key: str, value: Any) -> Any:
    default = DEFAULTS[key]
    if key == "expire_presets":
        if isinstance(value, (list, tuple)):
            values = list(value)
        else:
            values = str(value or "").split(",")
        cleaned: list[int] = []
        for item in values:
            try:
                hours = int(str(item).strip())
            except (TypeError, ValueError):
                continue
            if 0 <= hours <= 8760 and hours not in cleaned:
                cleaned.append(hours)
        return ",".join(str(item) for item in cleaned) or str(default)
    if key == "portal_width_mode":
        return "full" if str(value) == "full" else "fixed"
    if key == "portal_theme":
        return value if value in {"teal", "ocean", "sunset", "violet", "sakura"} else "teal"
    if key.startswith("hero_bg_"):
        return str(value or "").strip()[:500]
    if key == "smtp_security":
        return value if value in {"ssl", "starttls", "none"} else "ssl"
    if key == "pickup_code_type":
        return "numeric" if str(value) == "numeric" else "alnum"
    if isinstance(default, bool):
        if isinstance(value, str):
            return value.strip().lower() in {"1", "true", "yes", "on"}
        return bool(value)
    if isinstance(default, int):
        try:
            number = int(value)
        except (TypeError, ValueError):
            return default
        if key == "portal_width_px":
            return max(960, min(1920, number))
        if key == "smtp_port":
            return max(1, min(65535, number))
        if key == "folder_max_files":
            return max(0, min(2000, number))
        return number
    return "" if value is None else str(value)


def get_settings(db: Session) -> dict[str, Any]:
    return settings_store.load(db)


def public_settings(db: Session) -> dict[str, Any]:
    cfg = get_settings(db)
    return {
        "site_name": cfg["site_name"],
        "site_subtitle": cfg["site_subtitle"],
        "site_description": cfg["site_description"],
        "announcement": cfg["announcement"],
        "max_file_size_mb": cfg["max_file_size_mb"],
        "folder_max_files": int(cfg.get("folder_max_files") or 0),
        "default_expire_hours": cfg["default_expire_hours"],
        "max_expire_hours": cfg["max_expire_hours"],
        "allow_permanent": cfg["allow_permanent"],
        "expire_options": expire_option_values(cfg),
        "default_max_downloads": cfg["default_max_downloads"],
        "max_downloads_limit": cfg["max_downloads_limit"],
        "allow_text": cfg["allow_text"],
        "text_max_chars": cfg["text_max_chars"],
        "allow_guest_upload": cfg["allow_guest_upload"],
        "upload_need_password": bool(cfg["upload_password_hash"]),
        "allow_registration": bool(cfg.get("allow_registration")),
        "email_ready": bool(
            cfg.get("smtp_enabled")
            and str(cfg.get("smtp_host") or "").strip()
            and (cfg.get("smtp_from_email") or cfg.get("smtp_username"))
        ),
        "portal_width_mode": cfg.get("portal_width_mode", "fixed"),
        "portal_width_px": int(cfg.get("portal_width_px") or 1200),
        "glass_blur": int(cfg.get("glass_blur") if cfg.get("glass_blur") is not None else 26),
        "glass_opacity": int(
            cfg.get("glass_opacity") if cfg.get("glass_opacity") is not None else 56
        ),
        "glass_saturation": int(
            cfg.get("glass_saturation") if cfg.get("glass_saturation") is not None else 175
        ),
        "portal_theme": cfg.get("portal_theme", "teal"),
        "hero_bg_teal": cfg.get("hero_bg_teal", "/hero-bg.webp"),
        "hero_bg_ocean": cfg.get("hero_bg_ocean", "/themes/ocean.webp"),
        "hero_bg_sunset": cfg.get("hero_bg_sunset", "/themes/sunset.webp"),
        "hero_bg_violet": cfg.get("hero_bg_violet", "/themes/violet.webp"),
        "hero_bg_sakura": cfg.get("hero_bg_sakura", "/themes/sakura.webp"),
        "pickup_code_type": cfg.get("pickup_code_type", "alnum"),
        "blocked_extensions": cfg.get("blocked_extensions", ""),
        "allowed_extensions": cfg.get("allowed_extensions", ""),
        "recycle_retention_days": int(cfg.get("recycle_retention_days") or 7),
    }


def extension_lists(cfg: dict[str, Any]) -> tuple[set[str], set[str]]:
    def _split(raw: Any) -> set[str]:
        items = set()
        for part in str(raw or "").replace(";", ",").split(","):
            ext = part.strip().lower().lstrip(".")
            if ext:
                items.add(ext)
        return items

    return _split(cfg.get("blocked_extensions")), _split(cfg.get("allowed_extensions"))


def expire_option_values(cfg: dict[str, Any]) -> list[int]:
    values: list[int] = []
    for item in str(cfg.get("expire_presets") or "1,24,72,168,720,0").split(","):
        try:
            hours = int(item)
        except ValueError:
            continue
        if hours < 0 or hours > int(cfg.get("max_expire_hours") or 720):
            continue
        if hours == 0 and not cfg.get("allow_permanent", True):
            continue
        if hours not in values:
            values.append(hours)
    return values or [int(cfg.get("default_expire_hours") or 24)]


def check_upload_password(db: Session, password: str | None) -> bool:
    cfg = get_settings(db)
    hashed = cfg.get("upload_password_hash") or ""
    if not hashed:
        return True
    return bool(password) and verify_password(password, hashed)


def admin_view(db: Session) -> dict[str, Any]:
    cfg = get_settings(db)
    view = {key: cfg[key] for key in DEFAULTS if key not in SENSITIVE_KEYS}
    view["upload_need_password"] = bool(cfg.get("upload_password_hash"))
    view["smtp_password_set"] = bool(cfg.get("smtp_password_enc"))
    return view
