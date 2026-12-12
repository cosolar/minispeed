"""后台定时任务：自动清理。"""

from __future__ import annotations

import logging

from apscheduler.schedulers.background import BackgroundScheduler

from app.services.cleanup import run_cleanup_job

logger = logging.getLogger("minispeed.scheduler")
scheduler = BackgroundScheduler(timezone="UTC")
JOB_ID = "auto-cleanup"


def start_scheduler(interval_minutes: int = 30) -> None:
    if scheduler.running:
        return
    scheduler.add_job(
        run_cleanup_job,
        "interval",
        minutes=max(1, interval_minutes),
        id=JOB_ID,
        max_instances=1,
        coalesce=True,
        replace_existing=True,
    )
    scheduler.start()
    logger.info("自动清理已启动，间隔 %s 分钟", interval_minutes)


def reschedule(interval_minutes: int) -> None:
    if not scheduler.running:
        start_scheduler(interval_minutes)
        return
    scheduler.reschedule_job(JOB_ID, trigger="interval", minutes=max(1, interval_minutes))
    logger.info("自动清理间隔调整为 %s 分钟", interval_minutes)


def shutdown_scheduler() -> None:
    if scheduler.running:
        scheduler.shutdown(wait=False)


def next_run_at() -> str | None:
    job = scheduler.get_job(JOB_ID) if scheduler.running else None
    if job is None or job.next_run_time is None:
        return None
    return job.next_run_time.isoformat()
