"""审计日志与按天统计。"""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import AuditLog, DailyStat, utcnow

_STAT_FIELDS = {
    "visits",
    "uploads",
    "downloads",
    "upload_bytes",
    "download_bytes",
    "failed_pickups",
}


def log_action(
    db: Session,
    action: str,
    *,
    target: str | None = None,
    detail: str | None = None,
    ip: str | None = None,
    user_agent: str | None = None,
    size: int = 0,
    success: bool = True,
    commit: bool = True,
) -> None:
    db.add(
        AuditLog(
            action=action,
            target=(target or "")[:128] or None,
            detail=(detail or "")[:500] or None,
            ip=(ip or "")[:64] or None,
            user_agent=(user_agent or "")[:255] or None,
            size=size,
            success=success,
        )
    )
    if commit:
        db.commit()


def bump_daily(db: Session, field: str, amount: int = 1, day: str | None = None) -> None:
    if field not in _STAT_FIELDS:
        raise ValueError(f"unknown stat field: {field}")
    key = day or utcnow().strftime("%Y-%m-%d")
    row = db.scalar(select(DailyStat).where(DailyStat.day == key))
    if row is None:
        row = DailyStat(day=key)
        db.add(row)
        db.flush()
    setattr(row, field, (getattr(row, field) or 0) + amount)
    if field in {"uploads", "downloads"}:
        # 上传/下载计数同时代表访问活跃度
        pass


def stat_range(db: Session, days: int) -> list[dict]:
    from datetime import timedelta

    today = utcnow().date()
    start = today - timedelta(days=days - 1)
    rows = {
        row.day: row
        for row in db.scalars(select(DailyStat).where(DailyStat.day >= start.isoformat()))
    }
    result = []
    for offset in range(days):
        day = (start + timedelta(days=offset)).isoformat()
        row = rows.get(day)
        result.append(
            {
                "day": day,
                "visits": row.visits if row else 0,
                "uploads": row.uploads if row else 0,
                "downloads": row.downloads if row else 0,
                "upload_bytes": row.upload_bytes if row else 0,
                "download_bytes": row.download_bytes if row else 0,
                "failed_pickups": row.failed_pickups if row else 0,
            }
        )
    return result


def cleanup_audit(db: Session, retention_days: int) -> int:
    from datetime import timedelta

    cutoff = utcnow() - timedelta(days=max(1, retention_days))
    rows = db.scalars(select(AuditLog).where(AuditLog.created_at < cutoff)).all()
    for row in rows:
        db.delete(row)
    db.commit()
    return len(rows)
