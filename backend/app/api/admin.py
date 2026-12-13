"""管理后台 API：认证、仪表盘、记录、文件、统计、审计、设置。"""

from __future__ import annotations

import os
import platform
import sys
import time as time_module
from datetime import datetime, timedelta, timezone
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.api.deps import current_admin
from app.core.config import settings as app_config
from app.core.database import get_db
from app.core.ratelimit import client_ip, login_limiter
from app.core.runtime import START_TIME
from app.core.security import (
    config_warnings,
    create_user_token,
    decrypt_pickup_code,
    hash_password,
    verify_password,
)
from app.models import (
    AuditLog,
    Blob,
    CleanupLog,
    DailyStat,
    PortalUser,
    Share,
    utcnow,
)
from app.schemas import (
    AdminLoginRequest,
    AdminShareBatchRequest,
    AdminUserPasswordReset,
    BlobDeleteRequest,
    ExtendRequest,
    SettingsUpdateRequest,
    SmtpTestRequest,
    UserQuotaRequest,
    UserStatusRequest,
)
from app.services import audit, cleanup, storage
from app.services import share as share_service
from app.services.mailer import MailError, send_test_email
from app.services.scheduler import next_run_at, reschedule
from app.services.settings import admin_view, get_settings, settings_store
from app.services.uploads import cleanup_stale_sessions

auth_router = APIRouter(prefix="/api/v1/admin/auth", tags=["admin"])
router = APIRouter(prefix="/api/v1/admin", tags=["admin"], dependencies=[Depends(current_admin)])


# --------------------------------------------------------------------------
# 认证：与前台共用账号，只认 is_admin 标记
# --------------------------------------------------------------------------
def _admin_payload(admin: PortalUser) -> dict:
    return {
        "id": admin.id,
        "username": admin.username or admin.email,
        "email": admin.email,
        "nickname": admin.nickname,
        "is_admin": bool(admin.is_admin),
        "last_login_at": admin.last_login_at.isoformat() + "Z" if admin.last_login_at else None,
        "last_login_ip": admin.last_login_ip,
        "must_change_password": bool(admin.must_change_password),
    }


@auth_router.post("/login")
def login(payload: AdminLoginRequest, request: Request, db: Session = Depends(get_db)):
    ip = client_ip(request)
    if not login_limiter.allow(f"login:{ip}", 8, 900):
        retry = login_limiter.retry_after(f"login:{ip}", 8, 900)
        raise HTTPException(
            status.HTTP_429_TOO_MANY_REQUESTS,
            f"登录尝试过于频繁，请 {max(1, retry // 60)} 分钟后再试",
        )
    account = payload.username.strip()
    admin = db.scalar(
        select(PortalUser).where(
            or_(PortalUser.username == account, PortalUser.email == account.lower())
        )
    )
    if (
        admin is None
        or not admin.is_admin
        or not verify_password(payload.password, admin.password_hash)
    ):
        audit.log_action(
            db,
            "login_fail",
            target=account,
            detail="管理员登录失败",
            ip=ip,
            user_agent=request.headers.get("user-agent", ""),
            success=False,
        )
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "用户名或密码错误")
    if admin.status != "active":
        raise HTTPException(status.HTTP_403_FORBIDDEN, "账号已被禁用")

    admin.last_login_at = utcnow()
    admin.last_login_ip = ip
    db.commit()
    login_limiter.reset(f"login:{ip}")
    audit.log_action(db, "login", target=admin.username or admin.email, detail="管理员登录", ip=ip)
    return {
        "access_token": create_user_token(str(admin.id), {"email": admin.email, "admin": True}),
        "token_type": "bearer",
        "expires_in": app_config.access_token_expire_minutes * 60,
        "admin": _admin_payload(admin),
    }


@auth_router.get("/me")
def me(admin: PortalUser = Depends(current_admin)):
    return _admin_payload(admin)


# --------------------------------------------------------------------------
# 仪表盘
# --------------------------------------------------------------------------
def _sum_range(db: Session, start, end, field: str) -> int:
    column = getattr(DailyStat, field)
    value = db.scalar(
        select(func.coalesce(func.sum(column), 0)).where(
            DailyStat.day >= start, DailyStat.day <= end
        )
    )
    return int(value or 0)


def _growth(current: int, previous: int) -> float | None:
    """没有上一周期基数时不虚构增长率。"""
    if previous <= 0:
        return None
    return round((current - previous) / previous * 100, 1)


@router.get("/dashboard")
def dashboard(db: Session = Depends(get_db)):
    now = utcnow()
    today = now.date()
    last7 = [(today - timedelta(days=i)).isoformat() for i in range(7)]
    prev7 = [(today - timedelta(days=i)).isoformat() for i in range(7, 14)]

    total_uploads = int(db.scalar(select(func.coalesce(func.sum(DailyStat.uploads), 0))) or 0)
    total_bytes = int(db.scalar(select(func.coalesce(func.sum(DailyStat.upload_bytes), 0))) or 0)
    cur_uploads = _sum_range(db, last7[-1], last7[0], "uploads")
    prev_uploads = _sum_range(db, prev7[-1], prev7[0], "uploads")
    cur_bytes = _sum_range(db, last7[-1], last7[0], "upload_bytes")
    prev_bytes = _sum_range(db, prev7[-1], prev7[0], "upload_bytes")

    since = now - timedelta(days=7)
    active_users = (
        db.scalar(
            select(func.count(func.distinct(Share.uploader_ip))).where(
                Share.created_at >= since, Share.uploader_ip.is_not(None)
            )
        )
        or 0
    )

    total_ops = (
        db.scalar(
            select(func.count(AuditLog.id)).where(
                AuditLog.created_at >= now - timedelta(days=7),
                AuditLog.action.in_(["upload", "download", "pickup", "login"]),
            )
        )
        or 0
    )
    failed_ops = (
        db.scalar(
            select(func.count(AuditLog.id)).where(
                AuditLog.created_at >= now - timedelta(days=7),
                AuditLog.action.in_(["upload", "download", "pickup", "login"]),
                AuditLog.success.is_(False),
            )
        )
        or 0
    )
    availability = round(100 - (failed_ops / total_ops * 100), 2) if total_ops else 100.0

    online = (
        db.scalar(
            select(func.count(func.distinct(AuditLog.ip))).where(
                AuditLog.created_at >= now - timedelta(minutes=15), AuditLog.ip.is_not(None)
            )
        )
        or 0
    )

    active_shares = (
        db.scalar(
            select(func.count(Share.id)).where(
                Share.status == "active",
                or_(Share.expire_at.is_(None), Share.expire_at > now),
            )
        )
        or 0
    )

    recent = db.scalars(select(Share).order_by(Share.created_at.desc()).limit(6)).all()
    usage = storage.storage_usage(db)

    return {
        "totals": {
            "transfers": total_uploads,
            "bytes": total_bytes,
            "active_shares": int(active_shares),
            "active_users": int(active_users),
            "availability": availability,
            "online_users": int(online),
        },
        "growth": {
            "transfers": _growth(cur_uploads, prev_uploads),
            "bytes": _growth(cur_bytes, prev_bytes),
            "users": _growth(
                int(active_users),
                int(
                    db.scalar(
                        select(func.count(func.distinct(Share.uploader_ip))).where(
                            Share.created_at >= now - timedelta(days=14),
                            Share.created_at < since,
                            Share.uploader_ip.is_not(None),
                        )
                    )
                    or 0
                ),
            ),
        },
        "today": {
            "uploads": _sum_range(db, today.isoformat(), today.isoformat(), "uploads"),
            "downloads": _sum_range(db, today.isoformat(), today.isoformat(), "downloads"),
        },
        "recent": [_row(share) for share in recent],
        "system": {
            "storage": usage,
            "uptime_seconds": int(time_module.time() - START_TIME),
            "cleanup_next_run": next_run_at(),
            "cleanup_enabled": get_settings(db).get("cleanup_enabled", True),
        },
    }


def _row(share: Share) -> dict:
    return {
        "id": share.id,
        "code": decrypt_pickup_code(share.code_enc),
        "kind": share.kind,
        "filename": share.filename,
        "size": share.size,
        "status": share_service.effective_status(share),
        "access_level": share.access_level or "code",
        "has_password": bool(share.access_password_hash),
        "link_key": share.link_key,
        "expire_at": share.expire_at.isoformat() + "Z" if share.expire_at else None,
        "max_downloads": share.max_downloads,
        "download_count": share.download_count,
        "created_at": share.created_at.isoformat() + "Z",
        "deleted_at": share.deleted_at.isoformat() + "Z" if share.deleted_at else None,
        "uploader_ip": share.uploader_ip,
        "user_id": share.user_id,
        "user_email": share.user.email if share.user else None,
    }


def _paginate(db: Session, stmt, page: int, size: int):
    total = db.scalar(select(func.count()).select_from(stmt.order_by(None).subquery())) or 0
    rows = db.scalars(stmt.limit(size).offset((page - 1) * size)).unique().all()
    return rows, int(total)


def _paginate_rows(db: Session, stmt, page: int, size: int):
    total = db.scalar(select(func.count()).select_from(stmt.order_by(None).subquery())) or 0
    rows = db.execute(stmt.limit(size).offset((page - 1) * size)).all()
    return rows, int(total)


# --------------------------------------------------------------------------
# 传输记录
# --------------------------------------------------------------------------
@router.get("/shares")
def list_shares(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=200),
    keyword: str | None = None,
    status_filter: str | None = Query(None, alias="status"),
    kind: str | None = None,
    user_id: int | None = None,
    db: Session = Depends(get_db),
):
    now = utcnow()
    stmt = select(Share)
    if user_id:
        stmt = stmt.where(Share.user_id == user_id)
    if keyword:
        kw = keyword.strip()
        clauses = [Share.filename.ilike(f"%{kw}%"), Share.note.ilike(f"%{kw}%")]
        clauses.append(
            Share.user_id.in_(select(PortalUser.id).where(PortalUser.email.ilike(f"%{kw}%")))
        )
        if len(kw) == 6:
            from app.core.security import pickup_code_index

            clauses.append(Share.code_index == pickup_code_index(kw.upper()))
        stmt = stmt.where(or_(*clauses))
    if kind in {"file", "text"}:
        stmt = stmt.where(Share.kind == kind)
    if status_filter == "active":
        stmt = stmt.where(
            Share.status == "active",
            or_(Share.expire_at.is_(None), Share.expire_at > now),
            or_(Share.max_downloads == 0, Share.download_count < Share.max_downloads),
        )
    elif status_filter == "expired":
        stmt = stmt.where(
            Share.status.in_(["expired", "destroyed"])
            | ((Share.status == "active") & (Share.expire_at <= now))
        )
    elif status_filter == "exhausted":
        stmt = stmt.where(
            or_(
                Share.status == "exhausted",
                (Share.status == "active")
                & (Share.max_downloads > 0)
                & (Share.download_count >= Share.max_downloads),
            )
        )
    elif status_filter == "deleted":
        stmt = stmt.where(Share.status == "deleted")
    stmt = stmt.order_by(Share.created_at.desc())

    rows, total = _paginate(db, stmt, page, size)
    return {
        "items": [_row(share) for share in rows],
        "total": total,
        "page": page,
        "size": size,
    }


@router.get("/shares/{share_id}")
def share_detail(share_id: int, db: Session = Depends(get_db)):
    share = db.get(Share, share_id)
    if share is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "记录不存在")
    logs = db.scalars(
        select(AuditLog)
        .where(AuditLog.target == share_service.code_of(share))
        .order_by(AuditLog.created_at.desc())
        .limit(30)
    ).all()
    return {
        "share": _row(share),
        "audit": [
            {
                "action": log.action,
                "detail": log.detail,
                "ip": log.ip,
                "size": log.size,
                "success": log.success,
                "created_at": log.created_at.isoformat() + "Z",
            }
            for log in logs
        ],
    }


@router.delete("/shares/{share_id}")
def delete_share(share_id: int, request: Request, db: Session = Depends(get_db)):
    share = db.get(Share, share_id)
    if share is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "记录不存在")
    code = share_service.code_of(share)
    freed = share_service.delete_share(db, share)
    db.commit()
    audit.log_action(db, "delete", target=code, detail="管理员删除分享", ip=client_ip(request))
    return {"deleted": True, "freed_bytes": freed}


@router.post("/shares/{share_id}/extend")
def extend_share(
    share_id: int, payload: ExtendRequest, request: Request, db: Session = Depends(get_db)
):
    share = db.get(Share, share_id)
    if share is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "记录不存在")
    share_service.extend_share(db, share, payload.hours)
    db.commit()
    audit.log_action(
        db,
        "settings",
        target=share_service.code_of(share),
        detail=f"有效期延长 {payload.hours} 小时",
        ip=client_ip(request),
    )
    return _row(share)


@router.post("/shares/batch")
def batch_shares(
    payload: AdminShareBatchRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    rows = db.scalars(select(Share).where(Share.id.in_(payload.ids))).all()
    affected = 0
    for share in rows:
        if payload.action == "delete":
            share_service.delete_share(db, share)
            affected += 1
        elif payload.action == "destroy":
            if share.status in {"active", "expired", "exhausted"}:
                share_service.destroy_content(db, share)
                affected += 1
        elif payload.action == "expire":
            share.status = "expired"
            if share.expire_at is None or share.expire_at > utcnow():
                share.expire_at = utcnow()
            affected += 1
    db.commit()
    audit.log_action(
        db,
        "delete",
        target=f"{len(rows)} 条",
        detail=f"管理员批量操作：{payload.action}",
        ip=client_ip(request),
    )
    return {"affected": affected}


@router.post("/shares/{share_id}/reset-downloads")
def reset_downloads(share_id: int, request: Request, db: Session = Depends(get_db)):
    share = db.get(Share, share_id)
    if share is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "记录不存在")
    share.download_count = 0
    if share.status == "exhausted":
        share.status = "active"
    db.commit()
    audit.log_action(
        db,
        "settings",
        target=share_service.code_of(share),
        detail="管理员重置取件计数",
        ip=client_ip(request),
    )
    return _row(share)


# --------------------------------------------------------------------------
# 文件管理
# --------------------------------------------------------------------------
@router.get("/files")
def list_files(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=200),
    keyword: str | None = None,
    db: Session = Depends(get_db),
):
    stmt = (
        select(Blob, func.count(Share.id).label("share_count"))
        .outerjoin(Share, Share.blob_id == Blob.id)
        .group_by(Blob.id)
        .order_by(Blob.created_at.desc())
    )
    if keyword:
        kw = keyword.strip()
        stmt = stmt.where(
            or_(
                Blob.sha256.like(f"{kw}%"),
                Blob.id.in_(select(Share.blob_id).where(Share.filename.ilike(f"%{kw}%"))),
            )
        )
    rows, total = _paginate_rows(db, stmt, page, size)
    items = []
    for blob, share_count in rows:
        sample = db.scalar(select(Share.filename).where(Share.blob_id == blob.id).limit(1))
        items.append(
            {
                "id": blob.id,
                "sha256": blob.sha256,
                "filename": sample or "（无关联记录）",
                "size": blob.size,
                "stored_size": blob.stored_size,
                "share_count": int(share_count),
                "created_at": blob.created_at.isoformat() + "Z",
            }
        )
    return {"items": items, "total": total, "page": page, "size": size}


@router.delete("/files/{blob_id}")
def delete_file(
    blob_id: int, payload: BlobDeleteRequest, request: Request, db: Session = Depends(get_db)
):
    blob = db.get(Blob, blob_id)
    if blob is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "文件不存在")
    shares = db.scalars(select(Share).where(Share.blob_id == blob.id)).all()
    if shares and not payload.force:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            f"该文件仍被 {len(shares)} 条传输记录引用，需强制删除才能一并清理",
        )
    for share in shares:
        db.delete(share)
    db.flush()
    freed = storage.delete_blob_file(blob)
    db.delete(blob)
    db.commit()
    audit.log_action(
        db,
        "delete",
        target=blob.sha256[:16],
        detail=f"管理员删除密文（连带 {len(shares)} 条记录）",
        ip=client_ip(request),
        size=freed,
    )
    return {"deleted": True, "freed_bytes": freed, "removed_shares": len(shares)}


# --------------------------------------------------------------------------
# 系统设置
# --------------------------------------------------------------------------
@router.get("/settings")
def read_settings(db: Session = Depends(get_db)):
    return admin_view(db)


@router.put("/settings")
def update_settings(
    payload: SettingsUpdateRequest, request: Request, db: Session = Depends(get_db)
):
    data = payload.model_dump(exclude_unset=True)
    current = get_settings(db)
    merged = {**current, **data}
    if merged["default_expire_hours"] > merged["max_expire_hours"]:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "默认有效期不能大于最大有效期")
    if merged["default_max_downloads"] > (merged["max_downloads_limit"] or 10**9):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "默认下载次数不能超过上限设置")
    updated = settings_store.update(db, dict(data))
    reschedule(int(updated.get("cleanup_interval_minutes", 30)))
    audit.log_action(
        db,
        "settings",
        target="system",
        detail="更新系统设置: " + (", ".join(sorted(data.keys())) or "无变更"),
        ip=client_ip(request),
    )
    return admin_view(db)


@router.post("/settings/smtp/test")
def test_smtp(payload: SmtpTestRequest, request: Request, db: Session = Depends(get_db)):
    try:
        send_test_email(db, payload.to)
    except MailError as exc:
        audit.log_action(
            db,
            "settings",
            target="smtp",
            detail=f"SMTP 测试失败: {exc}",
            ip=client_ip(request),
            success=False,
        )
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(exc)) from exc
    audit.log_action(
        db,
        "settings",
        target="smtp",
        detail=f"SMTP 测试邮件已发送至 {payload.to}",
        ip=client_ip(request),
    )
    return {"sent": True}


# --------------------------------------------------------------------------
# 前台用户管理
# --------------------------------------------------------------------------
@router.get("/users")
def list_users(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=200),
    keyword: str | None = None,
    status_filter: str | None = Query(None, alias="status"),
    db: Session = Depends(get_db),
):
    base = select(PortalUser).where(PortalUser.is_admin.is_(False))
    count_base = select(func.count()).select_from(PortalUser).where(PortalUser.is_admin.is_(False))
    if keyword:
        like = f"%{keyword.strip()}%"
        condition = or_(
            PortalUser.email.ilike(like),
            PortalUser.nickname.ilike(like),
            PortalUser.username.ilike(like),
        )
        base = base.where(condition)
        count_base = count_base.where(condition)
    if status_filter in {"active", "disabled"}:
        base = base.where(PortalUser.status == status_filter)
        count_base = count_base.where(PortalUser.status == status_filter)

    total = int(db.scalar(count_base) or 0)
    users = db.scalars(
        base.order_by(PortalUser.created_at.desc()).limit(size).offset((page - 1) * size)
    ).all()
    counts = {
        row[0]: {"shares": int(row[1]), "bytes": int(row[2] or 0)}
        for row in db.execute(
            select(
                Share.user_id,
                func.count(Share.id),
                func.coalesce(func.sum(Share.size), 0),
            )
            .where(Share.user_id.is_not(None))
            .group_by(Share.user_id)
        ).all()
    }
    now = utcnow()
    default_quota = int(get_settings(db).get("default_user_quota_mb") or 0)
    summary = {
        "total": int(db.scalar(select(func.count(PortalUser.id))) or 0),
        "active": int(
            db.scalar(select(func.count(PortalUser.id)).where(PortalUser.status == "active")) or 0
        ),
        "disabled": int(
            db.scalar(select(func.count(PortalUser.id)).where(PortalUser.status == "disabled")) or 0
        ),
        "new_7d": int(
            db.scalar(
                select(func.count(PortalUser.id)).where(
                    PortalUser.created_at >= now - timedelta(days=7)
                )
            )
            or 0
        ),
    }
    return {
        "items": [
            {
                "id": user.id,
                "email": user.email,
                "nickname": user.nickname,
                "status": user.status,
                "email_verified": bool(user.email_verified_at),
                "created_at": user.created_at.isoformat() + "Z",
                "last_login_at": user.last_login_at.isoformat() + "Z"
                if user.last_login_at
                else None,
                "last_login_ip": user.last_login_ip,
                "share_count": counts.get(user.id, {}).get("shares", 0),
                "bytes": counts.get(user.id, {}).get("bytes", 0),
                "quota_mb": int(user.storage_quota_mb or 0) or default_quota,
                "used_bytes": share_service.user_used_bytes(db, user.id),
            }
            for user in users
        ],
        "total": total,
        "summary": summary,
        "page": page,
        "size": size,
    }


@router.post("/users/{user_id}/quota")
def set_user_quota(
    user_id: int,
    payload: UserQuotaRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    user = db.get(PortalUser, user_id)
    if user is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "用户不存在")
    user.storage_quota_mb = payload.quota_mb
    db.commit()
    audit.log_action(
        db,
        "user_manage",
        target=user.email,
        detail=f"设置存储配额 {payload.quota_mb} MB",
        ip=client_ip(request),
    )
    return {"updated": True, "quota_mb": user.storage_quota_mb}


@router.post("/users/{user_id}/status")
def set_user_status(
    user_id: int,
    payload: UserStatusRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    user = db.get(PortalUser, user_id)
    if user is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "用户不存在")
    user.status = payload.status
    db.commit()
    audit.log_action(
        db,
        "user_manage",
        target=user.email,
        detail=f"{'启用' if payload.status == 'active' else '禁用'}前台用户",
        ip=client_ip(request),
    )
    return {"updated": True, "status": user.status}


@router.post("/users/{user_id}/password")
def reset_user_password(
    user_id: int,
    payload: AdminUserPasswordReset,
    request: Request,
    db: Session = Depends(get_db),
):
    user = db.get(PortalUser, user_id)
    if user is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "用户不存在")
    user.password_hash = hash_password(payload.new_password)
    db.commit()
    audit.log_action(
        db,
        "user_manage",
        target=user.email,
        detail="管理员重置前台用户密码",
        ip=client_ip(request),
    )
    return {"updated": True}


@router.delete("/users/{user_id}")
def delete_user(user_id: int, request: Request, db: Session = Depends(get_db)):
    user = db.get(PortalUser, user_id)
    if user is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "用户不存在")
    email = user.email
    db.query(Share).filter(Share.user_id == user.id).update({Share.user_id: None})
    db.delete(user)
    db.commit()
    audit.log_action(
        db,
        "user_manage",
        target=email,
        detail="删除前台用户，历史分享转为匿名",
        ip=client_ip(request),
    )
    return {"deleted": True}


# --------------------------------------------------------------------------
# 访问统计
# --------------------------------------------------------------------------
@router.get("/stats/overview")
def stats_overview(days: int = Query(30, ge=7, le=90), db: Session = Depends(get_db)):
    series = audit.stat_range(db, days)
    return {
        "days": days,
        "series": series,
        "summary": {
            "uploads": sum(item["uploads"] for item in series),
            "downloads": sum(item["downloads"] for item in series),
            "upload_bytes": sum(item["upload_bytes"] for item in series),
            "download_bytes": sum(item["download_bytes"] for item in series),
            "failed_pickups": sum(item["failed_pickups"] for item in series),
        },
    }


@router.get("/stats/types")
def stats_types(db: Session = Depends(get_db)):
    rows = db.execute(select(Share.filename, Share.size).where(Share.kind == "file")).all()
    buckets: dict[str, dict] = {}
    for filename, size in rows:
        ext = Path(filename or "").suffix.lower().lstrip(".")
        ext = ext or "other"
        group = _ext_group(ext)
        item = buckets.setdefault(group, {"name": group, "count": 0, "bytes": 0})
        item["count"] += 1
        item["bytes"] += int(size or 0)
    text_count, text_bytes = db.execute(
        select(func.count(Share.id), func.coalesce(func.sum(Share.size), 0)).where(
            Share.kind == "text"
        )
    ).one()
    if text_count:
        buckets["text"] = {
            "name": "text",
            "count": int(text_count),
            "bytes": int(text_bytes or 0),
        }
    total = sum(item["count"] for item in buckets.values()) or 1
    result = sorted(buckets.values(), key=lambda item: item["count"], reverse=True)
    for item in result:
        item["percent"] = round(item["count"] / total * 100, 1)
    return {"items": result, "total": sum(item["count"] for item in buckets.values())}


def _ext_group(ext: str) -> str:
    mapping = {
        "image": {"jpg", "jpeg", "png", "gif", "webp", "svg", "bmp", "heic", "avif"},
        "video": {"mp4", "mov", "mkv", "avi", "webm", "flv", "wmv", "m4v"},
        "audio": {"mp3", "wav", "flac", "aac", "ogg", "m4a", "wma"},
        "document": {"pdf", "doc", "docx", "xls", "xlsx", "ppt", "pptx", "txt", "md", "csv"},
        "archive": {"zip", "rar", "7z", "tar", "gz", "bz2", "xz"},
        "code": {"js", "ts", "py", "go", "java", "c", "cpp", "rs", "json", "html", "css", "sql"},
    }
    for group, extensions in mapping.items():
        if ext in extensions:
            return group
    return "other"


@router.get("/stats/top")
def stats_top(limit: int = Query(8, ge=1, le=50), db: Session = Depends(get_db)):
    rows = db.scalars(
        select(Share)
        .where(Share.download_count > 0)
        .order_by(Share.download_count.desc(), Share.size.desc())
        .limit(limit)
    ).all()
    return {"items": [_row(share) for share in rows]}


# --------------------------------------------------------------------------
# 安全审计
# --------------------------------------------------------------------------
@router.get("/audit")
def list_audit(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=200),
    action: str | None = None,
    success: bool | None = None,
    keyword: str | None = None,
    days: int = Query(30, ge=1, le=365),
    db: Session = Depends(get_db),
):
    stmt = select(AuditLog).where(AuditLog.created_at >= utcnow() - timedelta(days=days))
    if action:
        stmt = stmt.where(AuditLog.action == action)
    if success is not None:
        stmt = stmt.where(AuditLog.success.is_(success))
    if keyword:
        kw = f"%{keyword.strip()}%"
        stmt = stmt.where(
            or_(AuditLog.target.ilike(kw), AuditLog.detail.ilike(kw), AuditLog.ip.ilike(kw))
        )
    stmt = stmt.order_by(AuditLog.created_at.desc())
    rows, total = _paginate(db, stmt, page, size)
    actions = db.scalars(select(AuditLog.action).distinct().order_by(AuditLog.action)).all()
    return {
        "items": [
            {
                "id": log.id,
                "action": log.action,
                "target": log.target,
                "detail": log.detail,
                "ip": log.ip,
                "user_agent": log.user_agent,
                "size": log.size,
                "success": log.success,
                "created_at": log.created_at.isoformat() + "Z",
            }
            for log in rows
        ],
        "total": total,
        "page": page,
        "size": size,
        "actions": list(actions),
    }


# --------------------------------------------------------------------------
# 存储与清理
# --------------------------------------------------------------------------
@router.get("/storage")
def storage_info(db: Session = Depends(get_db)):
    cfg = get_settings(db)
    usage = storage.storage_usage(db)
    quota_gb = int(cfg.get("storage_quota_gb") or 0)
    quota_bytes = quota_gb * 1024**3
    largest = db.scalars(select(Blob).order_by(Blob.size.desc()).limit(5)).all()
    orphans = db.scalar(select(func.count(Blob.id)).where(Blob.ref_count <= 0)) or 0
    expired_pending = (
        db.scalar(
            select(func.count(Share.id)).where(
                Share.status == "active", Share.expire_at.is_not(None), Share.expire_at <= utcnow()
            )
        )
        or 0
    )
    return {
        "usage": usage,
        "quota": {
            "limit_gb": quota_gb,
            "limit_bytes": quota_bytes,
            "used_bytes": usage["blob_bytes"],
            "percent": round(usage["blob_bytes"] / quota_bytes * 100, 1) if quota_bytes else 0,
        },
        "largest": [
            {
                "id": blob.id,
                "filename": db.scalar(
                    select(Share.filename).where(Share.blob_id == blob.id).limit(1)
                ),
                "size": blob.size,
                "stored_size": blob.stored_size,
            }
            for blob in largest
        ],
        "orphans": int(orphans),
        "expired_pending": int(expired_pending),
        "cleanup": {
            "enabled": cfg.get("cleanup_enabled", True),
            "interval_minutes": cfg.get("cleanup_interval_minutes", 30),
            "next_run": next_run_at(),
        },
    }


@router.post("/cleanup/run")
def run_cleanup_now(request: Request, db: Session = Depends(get_db)):
    result = cleanup.run_cleanup(db, trigger="manual")
    audit.log_action(
        db,
        "cleanup",
        target="system",
        detail=f"手动清理完成，释放 {result['freed_bytes']} 字节",
        ip=client_ip(request),
    )
    return result


@router.get("/cleanup/logs")
def cleanup_logs(limit: int = Query(10, ge=1, le=100), db: Session = Depends(get_db)):
    rows = db.scalars(select(CleanupLog).order_by(CleanupLog.created_at.desc()).limit(limit)).all()
    return {
        "items": [
            {
                "id": row.id,
                "trigger": row.trigger,
                "removed_shares": row.removed_shares,
                "removed_blobs": row.removed_blobs,
                "removed_sessions": row.removed_sessions,
                "freed_bytes": row.freed_bytes,
                "duration_ms": row.duration_ms,
                "message": row.message,
                "created_at": row.created_at.isoformat() + "Z",
            }
            for row in rows
        ]
    }


# --------------------------------------------------------------------------
# 关于 / 系统状态
# --------------------------------------------------------------------------
@router.get("/system")
def system_info(db: Session = Depends(get_db)):
    usage = storage.storage_usage(db)
    db_url = app_config.database_url
    if "@" in db_url:
        head, tail = db_url.split("@", 1)
        db_url = head.split("://")[0] + "://***@" + tail
    return {
        "app": {
            "name": app_config.app_name,
            "version": app_config.version,
            "python": sys.version.split()[0],
            "platform": f"{platform.system()} {platform.release()}",
            "pid": os.getpid(),
            "started_at": datetime.fromtimestamp(START_TIME, timezone.utc)
            .isoformat()
            .replace("+00:00", "Z"),
            "uptime_seconds": int(time_module.time() - START_TIME),
        },
        "database": {
            "dialect": db.bind.dialect.name if db.bind else "unknown",
            "url": db_url,
            "shares": int(db.scalar(select(func.count(Share.id))) or 0),
            "blobs": int(db.scalar(select(func.count(Blob.id))) or 0),
            "audit_logs": int(db.scalar(select(func.count(AuditLog.id))) or 0),
            "admins": int(
                db.scalar(
                    select(func.count())
                    .select_from(PortalUser)
                    .where(PortalUser.is_admin.is_(True))
                )
                or 0
            ),
            "users": int(
                db.scalar(
                    select(func.count())
                    .select_from(PortalUser)
                    .where(PortalUser.is_admin.is_(False))
                )
                or 0
            ),
        },
        "storage": usage,
        "cleanup": {
            "next_run": next_run_at(),
            "enabled": bool(get_settings(db).get("cleanup_enabled", True)),
        },
        "warnings": config_warnings,
        "links": {
            "repository": os.getenv("MINISPEED_REPOSITORY", "https://github.com/cosolar/minispeed"),
            "license": "AGPL-3.0",
        },
    }


@router.get("/upload-sessions/clean")
def clean_upload_sessions():
    count = cleanup_stale_sessions()
    return {"removed": count}
