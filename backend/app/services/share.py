"""分享（取件）业务：提取码生成、解析、失效与删除。"""

from __future__ import annotations

import hmac
import secrets
from datetime import datetime, timedelta

from sqlalchemy import or_, select, update
from sqlalchemy.orm import Session

from app.core.security import (
    decrypt_pickup_code,
    encrypt_pickup_code,
    hash_password,
    pickup_code_index,
    verify_password,
)
from app.models import Blob, Share, utcnow
from app.services import storage
from app.services.settings import get_settings

CODE_ALPHABET = "23456789ABCDEFGHJKLMNPQRSTUVWXYZ"  # 去掉 0/O/1/I
CODE_LENGTH = 6


class ShareError(Exception):
    def __init__(self, message: str, status_code: int = 400) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def _random_code(code_type: str = "alnum") -> str:
    if code_type == "numeric":
        return f"{secrets.randbelow(1_000_000):06d}"
    return "".join(secrets.choice(CODE_ALPHABET) for _ in range(CODE_LENGTH))


def generate_unique_code(db: Session, code_type: str = "alnum") -> str:
    for _ in range(20):
        code = _random_code(code_type)
        exists = db.scalar(select(Share.id).where(Share.code_index == pickup_code_index(code)))
        if not exists:
            return code
    raise ShareError("提取码生成失败，请重试", 500)


def effective_status(share: Share) -> str:
    if share.status == "deleted":
        return "deleted"
    if share.status == "active" and share.expire_at and share.expire_at <= utcnow():
        return "expired"
    if (
        share.status == "active"
        and share.max_downloads
        and share.download_count >= share.max_downloads
    ):
        return "exhausted"
    return share.status


def consume_download(db: Session, share: Share) -> bool:
    """原子递增下载次数；返回 False 表示次数已用尽（并发下不会超发）。"""
    bumped = db.execute(
        update(Share)
        .where(
            Share.id == share.id,
            or_(Share.max_downloads == 0, Share.download_count < Share.max_downloads),
        )
        .values(download_count=Share.download_count + 1)
    )
    if bumped.rowcount == 0:
        return False
    db.refresh(share)
    return True


def _expire_at(hours: int | None, cfg: dict) -> datetime | None:
    if hours is None or hours <= 0:
        if not cfg.get("allow_permanent", True):
            raise ShareError("当前站点不允许永久分享，请选择有效期")
        return None
    if hours > int(cfg["max_expire_hours"]):
        raise ShareError(f"有效期不能超过 {cfg['max_expire_hours']} 小时")
    return utcnow() + timedelta(hours=int(hours))


def create_share(
    db: Session,
    *,
    kind: str,
    size: int,
    filename: str | None = None,
    blob: Blob | None = None,
    text: str | None = None,
    expire_hours: int | None = None,
    max_downloads: int = 0,
    ip: str | None = None,
    user_agent: str | None = None,
    note: str | None = None,
    user_id: int | None = None,
    access_level: str = "code",
    access_password: str | None = None,
) -> tuple[Share, str]:
    cfg = get_settings(db)
    max_downloads = max(0, int(max_downloads or 0))
    limit = int(cfg.get("max_downloads_limit") or 0)
    if limit and max_downloads > limit:
        raise ShareError(f"下载次数上限不能超过 {limit}")

    if access_level not in {"code", "link", "password"}:
        access_level = "code"
    if access_level == "password" and not (access_password or "").strip():
        raise ShareError("请设置访问密码，或改为提取码分享")

    code = generate_unique_code(db, str(cfg.get("pickup_code_type") or "alnum"))
    share = Share(
        code_index=pickup_code_index(code),
        code_enc=encrypt_pickup_code(code),
        kind=kind,
        filename=filename,
        size=size,
        blob_id=blob.id if blob else None,
        text_enc=encrypt_pickup_code(text) if text is not None else None,
        status="active",
        access_level=access_level,
        access_password_hash=hash_password(access_password) if access_level == "password" else None,
        link_key=secrets.token_urlsafe(18) if access_level == "link" else None,
        expire_at=_expire_at(expire_hours, cfg),
        max_downloads=max_downloads,
        manage_token=secrets.token_urlsafe(24),
        uploader_ip=ip,
        user_agent=(user_agent or "")[:255] or None,
        note=(note or "")[:255] or None,
        user_id=user_id,
    )
    db.add(share)
    db.flush()
    return share, code


def share_payload(share: Share, code: str | None = None) -> dict:
    return {
        "id": share.id,
        "code": code or decrypt_pickup_code(share.code_enc),
        "kind": share.kind,
        "filename": share.filename,
        "size": share.size,
        "status": effective_status(share),
        "access_level": share.access_level or "code",
        "has_password": bool(share.access_password_hash),
        "link_key": share.link_key,
        "expire_at": share.expire_at.isoformat() + "Z" if share.expire_at else None,
        "max_downloads": share.max_downloads,
        "download_count": share.download_count,
        "created_at": share.created_at.isoformat() + "Z",
        "deleted_at": share.deleted_at.isoformat() + "Z" if share.deleted_at else None,
        "manage_token": share.manage_token,
    }


def public_share_payload(share: Share) -> dict:
    remaining = None
    if share.max_downloads:
        remaining = max(0, share.max_downloads - share.download_count)
    return {
        "id": share.id,
        "kind": share.kind,
        "filename": share.filename,
        "size": share.size,
        "status": effective_status(share),
        "access_level": share.access_level or "code",
        "has_password": bool(share.access_password_hash),
        "expire_at": share.expire_at.isoformat() + "Z" if share.expire_at else None,
        "download_count": share.download_count,
        "max_downloads": share.max_downloads,
        "remaining": remaining,
        "created_at": share.created_at.isoformat() + "Z",
    }


def find_by_code(db: Session, code: str) -> Share | None:
    code = (code or "").strip().upper()
    if len(code) != CODE_LENGTH:
        return None
    return db.scalar(select(Share).where(Share.code_index == pickup_code_index(code)))


def verify_access(share: Share, password: str | None, link_key: str | None) -> None:
    """按分享的访问级别校验：提取码 / 仅链接 / 提取码 + 访问密码。"""
    level = share.access_level or "code"
    if level == "link":
        if not link_key or not share.link_key or not hmac.compare_digest(share.link_key, link_key):
            raise ShareError("该分享仅限通过分享链接访问", 403)
    if level == "password":
        if not share.access_password_hash:
            return
        if not password:
            raise ShareError("该分享需要访问密码", 403)
        if not verify_password(password, share.access_password_hash):
            raise ShareError("访问密码不正确", 403)


def reset_code(db: Session, share: Share) -> str:
    cfg = get_settings(db)
    code = generate_unique_code(db, str(cfg.get("pickup_code_type") or "alnum"))
    share.code_index = pickup_code_index(code)
    share.code_enc = encrypt_pickup_code(code)
    db.flush()
    return code


def soft_delete(share: Share) -> None:
    share.status = "deleted"
    share.deleted_at = utcnow()


def restore(share: Share) -> None:
    share.status = "active"
    share.deleted_at = None


def destroy_content(db: Session, share: Share) -> int:
    """立即失效并释放密文/正文，保留空壳记录供审计。"""
    blob = share.blob
    share.blob_id = None
    share.text_enc = None
    share.status = "destroyed"
    db.flush()
    return storage.release_blob(db, blob)


def user_used_bytes(db: Session, user_id: int) -> int:
    from sqlalchemy import func

    return int(
        db.scalar(
            select(func.coalesce(func.sum(Share.size), 0)).where(
                Share.user_id == user_id, Share.status == "active"
            )
        )
        or 0
    )


def delete_share(db: Session, share: Share) -> int:
    """先解除外键引用再回收密文，避免删除 blob 时触发外键约束。"""
    blob = share.blob
    share.blob_id = None
    db.flush()
    freed = storage.release_blob(db, blob)
    db.delete(share)
    db.flush()
    return freed


def extend_share(db: Session, share: Share, hours: int) -> Share:
    base = share.expire_at if share.expire_at and share.expire_at > utcnow() else utcnow()
    share.expire_at = base + timedelta(hours=hours)
    share.status = "active"
    db.flush()
    return share


def read_text(share: Share) -> str:
    return decrypt_pickup_code(share.text_enc or "")


def code_of(share: Share) -> str:
    """从密文还原提取码，仅用于管理端展示与审计目标。"""
    try:
        return decrypt_pickup_code(share.code_enc)
    except Exception:
        return share.code_index[:8]
