"""前台 API：站点信息、上传（分片/秒传）、取件、下载。"""

from __future__ import annotations

import hmac
import mimetypes
import re
from pathlib import Path
from urllib.parse import quote

from fastapi import APIRouter, Depends, Header, HTTPException, Request, status
from fastapi.responses import FileResponse, StreamingResponse
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import optional_user
from app.core.config import settings as app_config
from app.core.database import SessionLocal, get_db
from app.core.ratelimit import client_ip, pickup_failure_limiter, upload_limiter
from app.core.security import create_download_ticket, decode_download_ticket
from app.models import Blob, PickupLog, PortalUser, Share
from app.schemas import PickupRequest, TextShareRequest, UploadCompleteRequest, UploadInitRequest
from app.services import audit, storage
from app.services import share as share_service
from app.services.settings import (
    check_upload_password,
    extension_lists,
    get_settings,
    public_settings,
)
from app.services.uploads import UploadSession

router = APIRouter(prefix="/api/v1", tags=["public"])

_ILLEGAL_CHARS = re.compile(r"[\x00-\x1f\x7f]")


def sanitize_filename(raw: str) -> str:
    name = (raw or "").replace("\\", "/").split("/")[-1]
    name = _ILLEGAL_CHARS.sub("", name).strip().strip(".")
    if not name:
        return "未命名文件"
    return name[:200]


def _quota_exceeded(db: Session, incoming: int, user: PortalUser | None = None) -> bool:
    cfg = get_settings(db)
    if user is not None:
        quota_mb = int(user.storage_quota_mb or 0) or int(cfg.get("default_user_quota_mb") or 0)
        if quota_mb <= 0:
            return False
        used = share_service.user_used_bytes(db, user.id)
        return used + incoming > quota_mb * 1024 * 1024
    quota_gb = int(cfg.get("storage_quota_gb") or 0)
    if quota_gb <= 0:
        return False
    used = storage.storage_usage(db)["stored_bytes"]
    return used + incoming > quota_gb * 1024**3


def check_extension(filename: str, cfg: dict) -> None:
    ext = Path(filename).suffix.lower().lstrip(".")
    blocked, allowed = extension_lists(cfg)
    if ext and ext in blocked:
        raise HTTPException(
            status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, f"出于安全考虑，禁止上传 .{ext} 类型文件"
        )
    if allowed and ext not in allowed:
        raise HTTPException(
            status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, f"本站仅允许上传：{', '.join(sorted(allowed))}"
        )


_EXECUTABLE_MAGIC = (
    b"MZ",
    b"\x7fELF",
    b"\xca\xfe\xba\xbe",
    b"\xfe\xed\xfa\xce",
    b"\xfe\xed\xfa\xcf",
    b"\xcf\xfa\xed\xfe",
)


def assert_safe_content(path: Path) -> None:
    """按魔数拦截改名的可执行文件，避免只靠后缀判断。"""
    try:
        with path.open("rb") as handle:
            head = handle.read(8)
    except OSError:
        return
    if any(head.startswith(signature) for signature in _EXECUTABLE_MAGIC):
        path.unlink(missing_ok=True)
        raise HTTPException(
            status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, "检测到可执行文件内容，已拒绝本次上传"
        )


def _check_upload_guard(
    db: Session, request: Request, size: int, password: str | None, filename: str | None = None
) -> None:
    cfg = get_settings(db)
    if not cfg.get("allow_guest_upload", True):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "站点已关闭访客上传")
    if not check_upload_password(db, password):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "上传口令不正确")
    if filename:
        check_extension(filename, cfg)
    max_bytes = int(cfg["max_file_size_mb"]) * 1024 * 1024
    if size > max_bytes:
        raise HTTPException(
            status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            f"文件超过单文件上限 {cfg['max_file_size_mb']} MB",
        )
    ip = client_ip(request)
    limit = int(cfg.get("upload_rate_limit") or 0)
    if not upload_limiter.allow(f"upload:{ip}", limit, 3600):
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, "上传过于频繁，请稍后再试")


def _valid_expire(hours: int | None, cfg: dict) -> int | None:
    if hours is None:
        hours = int(cfg.get("default_expire_hours") or 0)
    if hours > int(cfg["max_expire_hours"]):
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST, f"有效期不能超过 {cfg['max_expire_hours']} 小时"
        )
    return hours


@router.get("/site")
def site_info(db: Session = Depends(get_db)):
    cfg = get_settings(db)
    active = db.scalar(select(func.count(Share.id)).where(Share.status == "active")) or 0
    served = (
        db.scalar(select(func.coalesce(func.sum(Share.size), 0)).where(Share.kind == "file")) or 0
    )
    return {
        "version": app_config.version,
        "settings": public_settings(db),
        "stats": {
            "active_shares": int(active),
            "served_bytes": int(served),
            "max_file_size_mb": cfg["max_file_size_mb"],
        },
    }


@router.get("/health")
def health():
    return {"status": "ok", "version": app_config.version}


_AVATAR_NAME = re.compile(r"^[a-f0-9]{24}\.webp$")


@router.get("/avatar/{name}")
def avatar_image(name: str):
    """用户头像：文件名不可枚举，可被 img 标签直接引用（不校验登录态）。"""
    if not _AVATAR_NAME.match(name):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "头像不存在")
    path = app_config.avatar_dir / name
    if not path.is_file():
        raise HTTPException(status.HTTP_404_NOT_FOUND, "头像不存在")
    return FileResponse(
        path,
        media_type="image/webp",
        headers={"Cache-Control": "public, max-age=604800, immutable"},
    )


@router.post("/upload/init")
def upload_init(
    payload: UploadInitRequest,
    request: Request,
    db: Session = Depends(get_db),
    user: PortalUser | None = Depends(optional_user),
):
    cfg = get_settings(db)
    _check_upload_guard(db, request, payload.size, payload.password, payload.filename)
    expire_hours = _valid_expire(payload.expire_hours, cfg)
    filename = sanitize_filename(payload.filename)
    ip = client_ip(request)
    ua = request.headers.get("user-agent", "")

    # 秒传：客户端给出的摘要命中已有内容，直接生成取件码
    if payload.sha256:
        blob = db.scalar(
            select(Blob).where(Blob.sha256 == payload.sha256, Blob.size == payload.size)
        )
        if blob is not None:
            share, code = share_service.create_share(
                db,
                kind="file",
                filename=filename,
                size=blob.size,
                blob=blob,
                expire_hours=expire_hours,
                max_downloads=payload.max_downloads,
                ip=ip,
                user_agent=ua,
                note=payload.note,
                user_id=user.id if user else None,
                access_level=payload.access_level,
                access_password=payload.access_password,
            )
            blob.ref_count += 1
            db.commit()
            audit.log_action(
                db,
                "upload",
                target=code,
                detail=f"秒传 {filename}",
                ip=ip,
                user_agent=ua,
                size=share.size,
                commit=True,
            )
            audit.bump_daily(db, "uploads", 1)
            audit.bump_daily(db, "upload_bytes", share.size)
            db.commit()
            return {"instant": True, "share": share_service.share_payload(share, code)}

    if _quota_exceeded(db, payload.size, user):
        raise HTTPException(status.HTTP_507_INSUFFICIENT_STORAGE, "存储空间不足，请联系管理员扩容")

    total_chunks = max(1, -(-payload.size // app_config.chunk_size))
    session = UploadSession.create(
        {
            "filename": filename,
            "size": payload.size,
            "sha256": payload.sha256,
            "total_chunks": total_chunks,
            "expire_hours": expire_hours,
            "max_downloads": payload.max_downloads,
            "access_level": payload.access_level,
            "access_password": payload.access_password,
            "note": payload.note,
            "ip": ip,
            "user_agent": ua[:255],
            "user_id": user.id if user else None,
        }
    )
    return {
        "instant": False,
        "upload_id": session.id,
        "chunk_size": app_config.chunk_size,
        "total_chunks": total_chunks,
        "expires_in": app_config.upload_session_ttl_hours * 3600,
    }


@router.put("/upload/{upload_id}/chunk/{index}")
async def upload_chunk(upload_id: str, index: int, request: Request):
    session = UploadSession.load(upload_id)
    written = await session.save_chunk(index, request.stream())
    return {"index": index, "received": written, "uploaded": len(session.uploaded_indexes())}


@router.get("/upload/{upload_id}")
def upload_status(upload_id: str):
    session = UploadSession.load(upload_id)
    meta = session.meta
    uploaded = session.uploaded_indexes()
    return {
        "upload_id": upload_id,
        "filename": meta["filename"],
        "size": meta["size"],
        "total_chunks": meta["total_chunks"],
        "uploaded_chunks": uploaded,
    }


@router.post("/upload/{upload_id}/complete")
def upload_complete(
    upload_id: str,
    payload: UploadCompleteRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    session = UploadSession.load(upload_id)
    meta = session.meta
    owner = db.get(PortalUser, meta["user_id"]) if meta.get("user_id") else None
    if _quota_exceeded(db, meta["size"], owner):
        raise HTTPException(status.HTTP_507_INSUFFICIENT_STORAGE, "存储空间不足，请联系管理员扩容")
    merged = session.assemble()
    assert_safe_content(merged)
    from app.core.crypto import sha256_file

    actual_sha = sha256_file(merged)
    result = storage.register_blob(db, merged, actual_sha, meta["size"])
    share, code = share_service.create_share(
        db,
        kind="file",
        filename=meta["filename"],
        size=meta["size"],
        blob=result.blob,
        expire_hours=meta.get("expire_hours"),
        max_downloads=meta.get("max_downloads", 0),
        ip=meta.get("ip"),
        user_agent=meta.get("user_agent"),
        note=payload.note or meta.get("note"),
        user_id=meta.get("user_id"),
        access_level=meta.get("access_level") or "code",
        access_password=meta.get("access_password"),
    )
    db.commit()
    session.destroy()

    audit.log_action(
        db,
        "upload",
        target=code,
        detail=f"{meta['filename']} ({'新建密文' if result.created else '复用已有密文'})",
        ip=meta.get("ip"),
        user_agent=meta.get("user_agent"),
        size=meta["size"],
    )
    audit.bump_daily(db, "uploads")
    audit.bump_daily(db, "upload_bytes", meta["size"])
    db.commit()
    return {"instant": False, "share": share_service.share_payload(share, code)}


@router.post("/upload/text")
def upload_text(
    payload: TextShareRequest,
    request: Request,
    db: Session = Depends(get_db),
    user: PortalUser | None = Depends(optional_user),
):
    cfg = get_settings(db)
    if not cfg.get("allow_text", True):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "站点未开启文本分享")
    if len(payload.content) > int(cfg.get("text_max_chars") or 0):
        raise HTTPException(status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, "文本内容超过长度限制")
    raw_size = len(payload.content.encode("utf-8"))
    _check_upload_guard(db, request, raw_size, payload.password)
    expire_hours = _valid_expire(payload.expire_hours, cfg)
    if _quota_exceeded(db, raw_size, user):
        raise HTTPException(status.HTTP_507_INSUFFICIENT_STORAGE, "存储空间不足，请清理后再试")
    ip = client_ip(request)
    share, code = share_service.create_share(
        db,
        kind="text",
        size=raw_size,
        text=payload.content,
        expire_hours=expire_hours,
        max_downloads=payload.max_downloads,
        ip=ip,
        user_agent=request.headers.get("user-agent", ""),
        user_id=user.id if user else None,
        access_level=payload.access_level,
        access_password=payload.access_password,
    )
    db.commit()
    audit.log_action(db, "upload", target=code, detail="文本分享", ip=ip, size=raw_size)
    audit.bump_daily(db, "uploads")
    audit.bump_daily(db, "upload_bytes", raw_size)
    db.commit()
    return {"share": share_service.share_payload(share, code)}


@router.post("/pickup")
def pickup(
    payload: PickupRequest,
    request: Request,
    db: Session = Depends(get_db),
    user: PortalUser | None = Depends(optional_user),
):
    cfg = get_settings(db)
    ip = client_ip(request)
    ua = request.headers.get("user-agent", "")
    max_attempts = int(cfg.get("pickup_max_attempts") or 0)
    lock_seconds = int(cfg.get("pickup_lock_minutes") or 15) * 60
    lock_key = f"pickup:{ip}"

    if max_attempts and pickup_failure_limiter.count(lock_key, lock_seconds) >= max_attempts:
        retry = pickup_failure_limiter.retry_after(lock_key, max_attempts, lock_seconds)
        raise HTTPException(
            status.HTTP_429_TOO_MANY_REQUESTS,
            f"提取码错误次数过多，请 {max(1, retry // 60)} 分钟后再试",
            headers={"Retry-After": str(retry)},
        )

    share = share_service.find_by_code(db, payload.code)
    if share is None:
        pickup_failure_limiter.allow(lock_key, max_attempts or 10**9, lock_seconds)
        audit.log_action(
            db,
            "pickup_fail",
            target=payload.code[:12],
            detail="提取码不存在",
            ip=ip,
            user_agent=ua,
            success=False,
        )
        audit.bump_daily(db, "failed_pickups")
        db.commit()
        raise HTTPException(status.HTTP_404_NOT_FOUND, "提取码不存在，请核对后重试")

    state = share_service.effective_status(share)
    if state != "active":
        message = {
            "expired": "该分享已过期",
            "exhausted": "该分享的取件次数已用尽",
            "deleted": "该分享已被发送者删除",
            "destroyed": "该分享已被发送者销毁",
        }.get(state, "该分享不可用")
        raise HTTPException(status.HTTP_410_GONE, message)

    try:
        share_service.verify_access(share, payload.password, payload.link_key)
    except share_service.ShareError as exc:
        pickup_failure_limiter.allow(lock_key, max_attempts or 10**9, lock_seconds)
        audit.log_action(
            db,
            "pickup_fail",
            target=share_service.code_of(share),
            detail=exc.message,
            ip=ip,
            user_agent=ua,
            success=False,
        )
        db.commit()
        raise HTTPException(exc.status_code, exc.message) from exc

    pickup_failure_limiter.reset(lock_key)
    audit.log_action(
        db, "pickup", target=share_service.code_of(share), detail="取件成功", ip=ip, user_agent=ua
    )
    audit.bump_daily(db, "visits")
    db.add(
        PickupLog(
            share_id=share.id,
            kind=share.kind,
            filename=share.filename,
            size=share.size,
            picker_user_id=user.id if user else None,
            ip=ip,
            user_agent=(ua or "")[:255] or None,
        )
    )

    text: str | None = None
    if share.kind == "text":
        if not share_service.consume_download(db, share):
            db.rollback()
            raise HTTPException(status.HTTP_410_GONE, "该分享的取件次数已用尽")
        text = share_service.read_text(share)
        audit.bump_daily(db, "downloads", 1)
        audit.bump_daily(db, "download_bytes", share.size)
        if share.max_downloads and share.download_count >= share.max_downloads:
            # 文本取件达到上限后销毁正文，只保留审计记录
            share.status = "exhausted"
            share.text_enc = None
    db.commit()

    result = {
        "share": share_service.public_share_payload(share),
        "ticket": create_download_ticket(share.id, share.kind),
        "ticket_ttl": app_config.download_ticket_ttl_seconds,
    }
    if text is not None:
        result["text"] = text
    return result


@router.get("/download/{ticket}")
def download(ticket: str, inline: bool = False, db: Session = Depends(get_db)):
    payload = decode_download_ticket(ticket)
    if not payload:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "下载凭证无效或已过期，请重新提取")
    share = db.get(Share, int(payload["sub"]))
    if share is None or share.kind != "file" or share.blob is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "文件不存在或已被清理")
    state = share_service.effective_status(share)
    if state != "active":
        raise HTTPException(status.HTTP_410_GONE, "该分享已过期或次数已用尽")
    if payload.get("st") != "file":
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "凭证类型不匹配")

    blob = share.blob
    filename = share.filename or "download.bin"
    if not share_service.consume_download(db, share):
        db.rollback()
        raise HTTPException(status.HTTP_410_GONE, "该分享的取件次数已用尽")
    reached_limit = bool(share.max_downloads and share.download_count >= share.max_downloads)
    if reached_limit:
        share.status = "exhausted"
    audit.log_action(
        db,
        "download",
        target=share_service.code_of(share),
        detail=filename,
        size=share.size,
        commit=False,
    )
    audit.bump_daily(db, "downloads", 1)
    audit.bump_daily(db, "download_bytes", share.size)
    db.commit()

    stream = storage.decrypted_stream(blob)
    guessed = mimetypes.guess_type(filename)[0] or "application/octet-stream"
    # 仅允许安全的图片、纯文本与 PDF 内联预览；SVG / HTML 可携带脚本，一律按下载处理
    safe_inline = inline and (
        guessed == "application/pdf"
        or guessed == "text/plain"
        or (guessed.startswith("image/") and guessed != "image/svg+xml")
    )
    disposition = "inline" if safe_inline else "attachment"
    headers = {
        "Content-Disposition": f"{disposition}; filename*=UTF-8''{quote(filename)}",
        "Content-Length": str(blob.size),
        "X-Checksum-SHA256": blob.sha256,
        "X-Content-Type-Options": "nosniff",
        "Cache-Control": "no-store",
        "Accept-Ranges": "none",
    }
    response = StreamingResponse(
        stream,
        media_type=guessed if safe_inline else "application/octet-stream",
        headers=headers,
        background=_BurnAfterReading(share.id) if reached_limit else None,
    )
    return response


class _BurnAfterReading:
    """取件次数用尽后，响应发送完成即销毁密文（阅后即焚）。"""

    def __init__(self, share_id: int) -> None:
        self.share_id = share_id

    async def __call__(self) -> None:  # pragma: no cover - 由 Starlette 在响应结束后调用
        db = SessionLocal()
        try:
            share = db.get(Share, self.share_id)
            if share is not None and share.status == "exhausted" and share.blob is not None:
                blob = share.blob
                share.blob_id = None
                db.flush()
                storage.release_blob(db, blob)
                db.commit()
        except Exception:
            db.rollback()
        finally:
            db.close()


@router.delete("/share/{code}")
def delete_my_share(
    code: str,
    manage_token: str = Header(..., alias="X-Manage-Token"),
    db: Session = Depends(get_db),
):
    share = share_service.find_by_code(db, code)
    if share is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "分享不存在")
    if not hmac.compare_digest(share.manage_token, manage_token):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "无权删除该分享")
    share_service.delete_share(db, share)
    db.commit()
    audit.log_action(db, "delete", target=code, detail="发送者主动删除")
    return {"deleted": True}
