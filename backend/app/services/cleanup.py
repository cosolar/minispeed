"""过期清理与容量治理。"""

from __future__ import annotations

import time
from datetime import timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import SessionLocal
from app.models import Blob, CleanupLog, Share, utcnow
from app.services import audit, storage
from app.services import share as share_service
from app.services.settings import get_settings
from app.services.uploads import cleanup_stale_sessions


def _destroy_content(db: Session, share: Share) -> int:
    blob = share.blob
    share.blob_id = None
    share.text_enc = None
    if share.status == "active":
        share.status = "expired"
    db.flush()
    freed = storage.release_blob(db, blob)
    db.flush()
    return freed


def run_cleanup(db: Session, trigger: str = "auto") -> dict:
    started = time.perf_counter()
    cfg = get_settings(db)
    now = utcnow()
    expired_count = 0
    purged_count = 0
    freed = 0

    candidates = db.scalars(
        select(Share).where(
            Share.status == "active",
            Share.expire_at.is_not(None),
            Share.expire_at <= now,
        )
    ).all()
    for share in candidates:
        freed += _destroy_content(db, share)
        expired_count += 1
        audit.log_action(
            db,
            "expire",
            target=share_service.code_of(share),
            detail=f"分享 {share.filename or '文本'} 到期销毁",
            commit=False,
        )
    db.commit()

    # 次数用尽但内容尚未释放（例如清理任务恰好在下载中途执行）
    for share in db.scalars(select(Share).where(Share.status == "exhausted")).all():
        if share.blob_id is None and share.text_enc is None:
            continue
        blob = share.blob
        share.blob_id = None
        share.text_enc = None
        db.flush()
        freed += storage.release_blob(db, blob)
    db.commit()

    # 回收站到期：保留一段时间后物理清除
    recycle_days = max(1, int(cfg.get("recycle_retention_days", 7)))
    recycle_cutoff = now - timedelta(days=recycle_days)
    recycled = 0
    for share in db.scalars(
        select(Share).where(Share.status == "deleted", Share.deleted_at <= recycle_cutoff)
    ).all():
        freed += share_service.delete_share(db, share)
        recycled += 1
    db.commit()

    # 内容已销毁的历史记录保留一段时间供后台查阅
    cutoff = now - timedelta(days=max(1, int(cfg.get("record_retention_days", 30))))
    old = db.scalars(
        select(Share).where(Share.status.notin_(["active", "deleted"]), Share.created_at < cutoff)
    ).all()
    for share in old:
        blob = share.blob
        share.blob_id = None
        db.flush()
        freed += storage.release_blob(db, blob)
        db.delete(share)
        purged_count += 1
    db.commit()

    # 孤儿文件（引用为 0）
    removed_blobs = 0
    for blob in db.scalars(select(Blob).where(Blob.ref_count <= 0)).all():
        freed += storage.delete_blob_file(blob)
        db.delete(blob)
        removed_blobs += 1
    db.commit()

    removed_sessions = cleanup_stale_sessions()
    removed_audit = audit.cleanup_audit(db, int(cfg.get("audit_retention_days", 90)))

    duration_ms = int((time.perf_counter() - started) * 1000)
    log = CleanupLog(
        trigger=trigger,
        removed_shares=expired_count + purged_count,
        removed_blobs=removed_blobs,
        removed_sessions=removed_sessions,
        freed_bytes=freed,
        duration_ms=duration_ms,
        message=(
            f"过期销毁 {expired_count}，回收站清理 {recycled}，历史记录清理 {purged_count}，"
            f"临时分片 {removed_sessions}，审计日志 {removed_audit}"
        ),
    )
    db.add(log)
    db.commit()
    return {
        "expired_shares": expired_count,
        "purged_records": purged_count,
        "recycled": recycled,
        "removed_blobs": removed_blobs,
        "removed_sessions": removed_sessions,
        "removed_audit": removed_audit,
        "freed_bytes": freed,
        "duration_ms": duration_ms,
    }


def run_cleanup_job() -> None:
    db = SessionLocal()
    try:
        cfg = get_settings(db)
        if not cfg.get("cleanup_enabled", True):
            return
        run_cleanup(db, trigger="auto")
    except Exception as exc:  # pragma: no cover - 定时任务不应中断进程
        db.rollback()
        try:
            db.add(CleanupLog(trigger="auto", message=f"清理失败: {exc}"[:255]))
            db.commit()
        except Exception:
            db.rollback()
    finally:
        db.close()
