"""前台用户：邮箱验证码注册、登录、个人中心与传输历史。"""

from __future__ import annotations

import hashlib
import io
import secrets
from datetime import timedelta

from fastapi import APIRouter, Depends, File, HTTPException, Query, Request, UploadFile, status
from PIL import Image, UnidentifiedImageError
from sqlalchemy import func, or_, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.deps import current_user
from app.core.config import settings as app_config
from app.core.database import get_db
from app.core.ratelimit import client_ip, login_limiter
from app.core.security import (
    create_user_token,
    email_code_hash,
    hash_password,
    verify_password,
)
from app.models import (
    AuditLog,
    EmailCode,
    PasswordResetTicket,
    PickupLog,
    PortalUser,
    Share,
    utcnow,
)
from app.schemas import (
    EmailBindRequest,
    EmailCodeRequest,
    ForgotPasswordRequest,
    LoginEmailCodeRequest,
    LoginEmailRequest,
    PasswordResetRequest,
    ProfileUpdateRequest,
    ShareBatchRequest,
    ShareUpdateRequest,
    UserLoginRequest,
    UserPasswordChangeRequest,
    UserRegisterRequest,
)
from app.services import audit
from app.services import share as share_service
from app.services.geo import lookup_location
from app.services.mailer import (
    MailError,
    send_email_bind_code,
    send_login_code,
    send_verification_code,
    smtp_configured,
)
from app.services.settings import get_settings

auth_router = APIRouter(prefix="/api/v1/auth", tags=["portal-auth"])
user_router = APIRouter(prefix="/api/v1/user", tags=["portal-user"])

# 同一账号连续 3 次密码错误后，登录页切换为邮箱验证码登录
LOGIN_FAIL_LIMIT = 3
LOGIN_FAIL_WINDOW = 900
RESET_TICKET_TTL_MINUTES = 10


def _normalize_email(email: str) -> str:
    return (email or "").strip().lower()


def _mask_email(email: str) -> str:
    name, _, domain = (email or "").partition("@")
    if not domain:
        return "***"
    if len(name) <= 2:
        masked = name[:1] + "*"
    else:
        masked = name[:2] + "*" * min(6, len(name) - 2)
    return f"{masked}@{domain}"


def _find_user(db: Session, account: str) -> PortalUser | None:
    account = (account or "").strip()
    if not account:
        return None
    email = _normalize_email(account)
    return db.scalar(
        select(PortalUser).where(or_(PortalUser.email == email, PortalUser.username == account))
    )


def _user_payload(user: PortalUser) -> dict:
    return {
        "id": user.id,
        "email": user.email,
        "username": user.username,
        "nickname": user.nickname,
        "avatar_color": user.avatar_color,
        "avatar_url": user.avatar_url,
        "is_admin": bool(user.is_admin),
        "created_at": user.created_at.isoformat() + "Z",
        "last_login_at": user.last_login_at.isoformat() + "Z" if user.last_login_at else None,
        "last_login_ip": user.last_login_ip,
        "last_login_location": lookup_location(user.last_login_ip or ""),
    }


def _token_response(user: PortalUser) -> dict:
    return {
        "access_token": create_user_token(
            str(user.id), {"email": user.email, "admin": bool(user.is_admin)}
        ),
        "token_type": "bearer",
        "expires_in": app_config.access_token_expire_minutes * 60,
        "user": _user_payload(user),
    }


@auth_router.post("/email/code")
def send_code(payload: EmailCodeRequest, request: Request, db: Session = Depends(get_db)):
    cfg = get_settings(db)
    if not cfg.get("allow_registration"):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "站点暂未开放注册")
    if not smtp_configured(cfg):
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "邮件服务尚未配置，请联系管理员")
    email = _normalize_email(payload.email)
    if db.scalar(select(PortalUser.id).where(PortalUser.email == email)):
        raise HTTPException(status.HTTP_409_CONFLICT, "该邮箱已注册，请直接登录")

    ip = client_ip(request)
    if not login_limiter.allow(f"email-code-ip:{ip}", 10, 3600):
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, "请求过于频繁，请稍后再试")
    if not login_limiter.allow(f"email-code:{email}", 1, 60):
        retry = login_limiter.retry_after(f"email-code:{email}", 1, 60)
        raise HTTPException(
            status.HTTP_429_TOO_MANY_REQUESTS,
            f"验证码发送过于频繁，请 {max(1, retry)} 秒后再试",
        )

    ttl = int(cfg.get("email_code_ttl_minutes") or 10)
    code = f"{secrets.randbelow(1_000_000):06d}"
    db.execute(
        update(EmailCode)
        .where(
            EmailCode.email == email,
            EmailCode.purpose == "register",
            EmailCode.consumed.is_(False),
        )
        .values(consumed=True)
    )
    record = EmailCode(
        email=email,
        code_hash=email_code_hash(email, code),
        purpose="register",
        expires_at=utcnow() + timedelta(minutes=ttl),
        ip=ip,
    )
    db.add(record)
    db.commit()

    try:
        send_verification_code(db, email, code)
    except MailError as exc:
        record.consumed = True
        db.commit()
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, str(exc)) from exc

    audit.log_action(
        db,
        "register_code",
        target=email,
        detail="发送注册验证码",
        ip=ip,
        user_agent=request.headers.get("user-agent", ""),
    )
    return {"sent": True, "expires_in": ttl * 60}


@auth_router.post("/register")
def register(payload: UserRegisterRequest, request: Request, db: Session = Depends(get_db)):
    cfg = get_settings(db)
    if not cfg.get("allow_registration"):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "站点暂未开放注册")
    email = _normalize_email(payload.email)
    if db.scalar(select(PortalUser.id).where(PortalUser.email == email)):
        raise HTTPException(status.HTTP_409_CONFLICT, "该邮箱已注册，请直接登录")

    record = db.scalar(
        select(EmailCode)
        .where(
            EmailCode.email == email,
            EmailCode.purpose == "register",
            EmailCode.consumed.is_(False),
        )
        .order_by(EmailCode.created_at.desc())
    )
    if record is None or record.expires_at <= utcnow():
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "验证码已过期，请重新获取")
    if record.attempts >= 5:
        record.consumed = True
        db.commit()
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "验证码错误次数过多，请重新获取")
    if email_code_hash(email, payload.code) != record.code_hash:
        record.attempts += 1
        if record.attempts >= 5:
            record.consumed = True
        db.commit()
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "验证码不正确")

    nickname = (payload.nickname or "").strip() or email.split("@", 1)[0]
    user = PortalUser(
        email=email,
        nickname=nickname[:32],
        password_hash=hash_password(payload.password),
        email_verified_at=utcnow(),
        last_login_at=utcnow(),
        last_login_ip=client_ip(request),
    )
    record.consumed = True
    db.add(user)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "该邮箱已注册，请直接登录") from exc
    audit.log_action(
        db,
        "register",
        target=email,
        detail="前台用户注册成功",
        ip=client_ip(request),
        user_agent=request.headers.get("user-agent", ""),
    )
    return _token_response(user)


@auth_router.post("/login")
def login(payload: UserLoginRequest, request: Request, db: Session = Depends(get_db)):
    ip = client_ip(request)
    if not login_limiter.allow(f"portal-login:{ip}", 10, 900):
        retry = login_limiter.retry_after(f"portal-login:{ip}", 10, 900)
        raise HTTPException(
            status.HTTP_429_TOO_MANY_REQUESTS,
            f"登录尝试过于频繁，请 {max(1, retry // 60)} 分钟后再试",
        )
    account = (payload.email or "").strip()
    email = _normalize_email(account)
    user = _find_user(db, account)
    if user is None or not verify_password(payload.password, user.password_hash):
        # 按账号累计密码错误次数，第 3 次起引导改用邮箱验证码登录
        fail_key = f"portal-login-fail:{email or account.lower()}"
        login_limiter.allow(fail_key, LOGIN_FAIL_LIMIT, LOGIN_FAIL_WINDOW)
        fails = login_limiter.count(fail_key, LOGIN_FAIL_WINDOW)
        audit.log_action(
            db,
            "user_login_fail",
            target=account,
            detail="前台用户登录失败",
            ip=ip,
            user_agent=request.headers.get("user-agent", ""),
            success=False,
        )
        detail: dict = {"message": "账号或密码错误", "fail_count": fails}
        if fails >= LOGIN_FAIL_LIMIT:
            cfg = get_settings(db)
            detail.update(
                {
                    "message": f"密码已连续错误 {fails} 次，请改用邮箱验证码登录",
                    "email_login_required": True,
                    "email_login_ready": bool(user is not None and smtp_configured(cfg)),
                    "email_hint": _mask_email(user.email) if user is not None else None,
                    "account": account,
                }
            )
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail)
    if user.status != "active":
        raise HTTPException(status.HTTP_403_FORBIDDEN, "账号已被禁用，请联系管理员")
    user.last_login_at = utcnow()
    user.last_login_ip = ip
    db.commit()
    login_limiter.reset(f"portal-login:{ip}")
    login_limiter.reset(f"portal-login-fail:{email or account.lower()}")
    audit.log_action(
        db,
        "user_login",
        target=user.email,
        detail=f"前台用户登录（账号 {account}）",
        ip=ip,
        user_agent=request.headers.get("user-agent", ""),
    )
    return _token_response(user)


@auth_router.post("/login/email/code")
def send_login_email_code(
    payload: LoginEmailCodeRequest, request: Request, db: Session = Depends(get_db)
):
    """密码多次错误后，向账号绑定邮箱下发登录验证码。"""
    cfg = get_settings(db)
    ip = client_ip(request)
    user = _find_user(db, payload.account)
    if user is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "账号不存在，请检查邮箱或用户名")
    if user.status != "active":
        raise HTTPException(status.HTTP_403_FORBIDDEN, "账号已被禁用，请联系管理员")
    if not smtp_configured(cfg):
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "邮件服务尚未配置，请联系管理员")
    email = _normalize_email(user.email)

    if not login_limiter.allow(f"login-code-ip:{ip}", 10, 3600):
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, "请求过于频繁，请稍后再试")
    if not login_limiter.allow(f"login-code:{email}", 1, 60):
        retry = login_limiter.retry_after(f"login-code:{email}", 1, 60)
        raise HTTPException(
            status.HTTP_429_TOO_MANY_REQUESTS,
            f"验证码发送过于频繁，请 {max(1, retry)} 秒后再试",
        )

    ttl = int(cfg.get("email_code_ttl_minutes") or 10)
    code = f"{secrets.randbelow(1_000_000):06d}"
    db.execute(
        update(EmailCode)
        .where(
            EmailCode.email == email,
            EmailCode.purpose == "login",
            EmailCode.consumed.is_(False),
        )
        .values(consumed=True)
    )
    record = EmailCode(
        email=email,
        code_hash=email_code_hash(email, code),
        purpose="login",
        expires_at=utcnow() + timedelta(minutes=ttl),
        ip=ip,
    )
    db.add(record)
    db.commit()

    try:
        send_login_code(db, email, code)
    except MailError as exc:
        record.consumed = True
        db.commit()
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, str(exc)) from exc

    audit.log_action(
        db,
        "login_code",
        target=email,
        detail="发送登录验证码",
        ip=ip,
        user_agent=request.headers.get("user-agent", ""),
    )
    return {"sent": True, "expires_in": ttl * 60, "email_hint": _mask_email(email)}


def _issue_reset_ticket(db: Session, user_id: int, ip: str) -> tuple[str, int]:
    """签发一次性改密凭证，之前未使用的凭证立即失效。"""
    ticket = secrets.token_urlsafe(32)
    db.execute(
        update(PasswordResetTicket)
        .where(
            PasswordResetTicket.user_id == user_id,
            PasswordResetTicket.used.is_(False),
        )
        .values(used=True)
    )
    db.add(
        PasswordResetTicket(
            user_id=user_id,
            token_hash=hashlib.sha256(ticket.encode()).hexdigest(),
            expires_at=utcnow() + timedelta(minutes=RESET_TICKET_TTL_MINUTES),
            ip=ip,
        )
    )
    db.commit()
    return ticket, RESET_TICKET_TTL_MINUTES * 60


def _consume_login_code(db: Session, user: PortalUser, code: str) -> str:
    """校验并消费登录验证码，成功时返回规范化邮箱。"""
    email = _normalize_email(user.email)
    record = db.scalar(
        select(EmailCode)
        .where(
            EmailCode.email == email,
            EmailCode.purpose == "login",
            EmailCode.consumed.is_(False),
        )
        .order_by(EmailCode.created_at.desc())
    )
    if record is None or record.expires_at <= utcnow():
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "验证码已过期，请重新获取")
    if record.attempts >= 5:
        record.consumed = True
        db.commit()
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "验证码错误次数过多，请重新获取")
    if email_code_hash(email, code) != record.code_hash:
        record.attempts += 1
        if record.attempts >= 5:
            record.consumed = True
        db.commit()
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "验证码不正确")
    record.consumed = True
    return email


@auth_router.post("/login/email")
def login_by_email(payload: LoginEmailRequest, request: Request, db: Session = Depends(get_db)):
    """邮箱验证码登录：验证通过直接进入平台，并下发免原密码改密凭证。"""
    ip = client_ip(request)
    user = _find_user(db, payload.account)
    if user is None:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "验证码不正确")
    if user.status != "active":
        raise HTTPException(status.HTTP_403_FORBIDDEN, "账号已被禁用，请联系管理员")
    if not login_limiter.allow(f"login-code-verify:{ip}", 20, 900):
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, "尝试过于频繁，请稍后再试")

    email = _consume_login_code(db, user, payload.code)
    user.last_login_at = utcnow()
    user.last_login_ip = ip
    db.commit()
    login_limiter.reset(f"portal-login-fail:{email}")
    login_limiter.reset(f"portal-login:{ip}")

    ticket, ticket_ttl = _issue_reset_ticket(db, user.id, ip)
    audit.log_action(
        db,
        "user_login",
        target=email,
        detail="邮箱验证码登录",
        ip=ip,
        user_agent=request.headers.get("user-agent", ""),
    )
    data = _token_response(user)
    data["password_reset_ticket"] = ticket
    data["password_reset_expires_in"] = ticket_ttl
    return data


@auth_router.post("/password/reset")
def reset_password(payload: PasswordResetRequest, request: Request, db: Session = Depends(get_db)):
    """凭邮箱验证码登录后的一次性凭证重置密码，无需原密码。"""
    token_hash = hashlib.sha256(payload.ticket.strip().encode()).hexdigest()
    record = db.scalar(
        select(PasswordResetTicket).where(PasswordResetTicket.token_hash == token_hash)
    )
    if record is None or record.used or record.expires_at <= utcnow():
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "改密凭证已失效，请重新用邮箱验证码登录")
    user = db.get(PortalUser, record.user_id)
    if user is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "账号不存在")
    if verify_password(payload.new_password, user.password_hash):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "新密码不能与原密码相同")
    user.password_hash = hash_password(payload.new_password)
    user.must_change_password = False
    record.used = True
    db.commit()
    audit.log_action(
        db,
        "user_password",
        target=user.email,
        detail="邮箱验证码登录后重置密码",
        ip=client_ip(request),
        user_agent=request.headers.get("user-agent", ""),
    )
    return {"updated": True}


@auth_router.post("/password/forgot")
def forgot_password(
    payload: ForgotPasswordRequest, request: Request, db: Session = Depends(get_db)
):
    """忘记密码：邮箱验证码校验通过后直接重设密码，无需原密码、不登录。"""
    ip = client_ip(request)
    user = _find_user(db, payload.account)
    if user is None:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "验证码不正确")
    if user.status != "active":
        raise HTTPException(status.HTTP_403_FORBIDDEN, "账号已被禁用，请联系管理员")
    if not login_limiter.allow(f"login-code-verify:{ip}", 20, 900):
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, "尝试过于频繁，请稍后再试")

    email = _consume_login_code(db, user, payload.code)
    if verify_password(payload.new_password, user.password_hash):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "新密码不能与原密码相同")
    user.password_hash = hash_password(payload.new_password)
    user.must_change_password = False
    db.commit()
    login_limiter.reset(f"portal-login-fail:{email}")
    audit.log_action(
        db,
        "user_password",
        target=email,
        detail="通过邮箱验证码找回密码",
        ip=ip,
        user_agent=request.headers.get("user-agent", ""),
    )
    return {"updated": True}


@auth_router.get("/me")
def me(user: PortalUser = Depends(current_user)):
    return _user_payload(user)


@auth_router.post("/password")
def change_password(
    payload: UserPasswordChangeRequest,
    request: Request,
    user: PortalUser = Depends(current_user),
    db: Session = Depends(get_db),
):
    if not verify_password(payload.old_password, user.password_hash):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "原密码不正确")
    if payload.old_password == payload.new_password:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "新密码不能与原密码相同")
    user.password_hash = hash_password(payload.new_password)
    db.commit()
    audit.log_action(
        db, "user_password", target=user.email, detail="前台用户修改密码", ip=client_ip(request)
    )
    return {"updated": True}


def _quota_mb(user: PortalUser, cfg: dict) -> int:
    return int(user.storage_quota_mb or 0) or int(cfg.get("default_user_quota_mb") or 0)


def _user_share_payload(share: Share) -> dict:
    payload = share_service.share_payload(share)
    payload["remaining"] = (
        max(0, share.max_downloads - share.download_count) if share.max_downloads else None
    )
    payload["note"] = share.note
    return payload


def _apply_state(stmt, state: str):
    now = utcnow()
    active_condition = (
        Share.status == "active",
        or_(Share.expire_at.is_(None), Share.expire_at > now),
        or_(Share.max_downloads == 0, Share.download_count < Share.max_downloads),
    )
    if state == "active":
        return stmt.where(*active_condition)
    if state == "invalid":
        return stmt.where(Share.status.in_(["expired", "exhausted", "destroyed"]))
    if state == "deleted":
        return stmt.where(Share.status == "deleted")
    return stmt.where(Share.status != "deleted")


@user_router.get("/profile")
def my_profile(user: PortalUser = Depends(current_user), db: Session = Depends(get_db)):
    cfg = get_settings(db)
    quota_mb = _quota_mb(user, cfg)
    used = share_service.user_used_bytes(db, user.id)
    payload = _user_payload(user)
    payload.update(
        {
            "quota_mb": quota_mb,
            "used_bytes": used,
            "quota_bytes": quota_mb * 1024 * 1024 if quota_mb else 0,
        }
    )
    return payload


@user_router.patch("/profile")
def update_profile(
    payload: ProfileUpdateRequest,
    request: Request,
    user: PortalUser = Depends(current_user),
    db: Session = Depends(get_db),
):
    changes: list[str] = []
    nickname = (payload.nickname or "").strip()
    if nickname and nickname != (user.nickname or ""):
        user.nickname = nickname[:32]
        changes.append("昵称")
    if payload.avatar_color and payload.avatar_color != (user.avatar_color or ""):
        user.avatar_color = payload.avatar_color
        changes.append("头像配色")
    if changes:
        db.commit()
        audit.log_action(
            db,
            "user_profile",
            target=user.email,
            detail="更新" + "、".join(changes),
            ip=client_ip(request),
        )
    return _user_payload(user)


AVATAR_URL_PREFIX = "/api/v1/avatar/"
AVATAR_MAX_BYTES = 8 * 1024 * 1024
AVATAR_EDGE = 512


def _avatar_filename(url: str | None) -> str | None:
    """从 avatar_url 中还原落盘文件名，仅接受本站前缀。"""
    if not url or not url.startswith(AVATAR_URL_PREFIX):
        return None
    return url[len(AVATAR_URL_PREFIX) :] or None


def _drop_avatar_file(url: str | None) -> None:
    name = _avatar_filename(url)
    if name:
        (app_config.avatar_dir / name).unlink(missing_ok=True)


@user_router.post("/avatar")
async def upload_avatar(
    request: Request,
    file: UploadFile = File(...),
    user: PortalUser = Depends(current_user),
    db: Session = Depends(get_db),
):
    """统一转成 512px WebP，既压缩体积也避免把原始大图直接落盘。"""
    raw = await file.read()
    if not raw:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "请选择一张图片")
    if len(raw) > AVATAR_MAX_BYTES:
        raise HTTPException(status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, "头像图片不能超过 8 MB")
    try:
        image = Image.open(io.BytesIO(raw))
        image.load()
    except (UnidentifiedImageError, OSError, ValueError):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "无法识别的图片格式")

    image = image.convert("RGBA")
    image.thumbnail((AVATAR_EDGE, AVATAR_EDGE), Image.Resampling.LANCZOS)

    app_config.avatar_dir.mkdir(parents=True, exist_ok=True)
    name = f"{secrets.token_hex(12)}.webp"
    image.save(app_config.avatar_dir / name, "WEBP", quality=88, method=6)

    old_url = user.avatar_url
    user.avatar_url = AVATAR_URL_PREFIX + name
    db.commit()
    _drop_avatar_file(old_url)
    audit.log_action(db, "user_avatar", target=user.email, detail="更新头像", ip=client_ip(request))
    return _user_payload(user)


@user_router.delete("/avatar")
def remove_avatar(
    request: Request,
    user: PortalUser = Depends(current_user),
    db: Session = Depends(get_db),
):
    old_url = user.avatar_url
    user.avatar_url = None
    db.commit()
    _drop_avatar_file(old_url)
    audit.log_action(db, "user_avatar", target=user.email, detail="移除头像", ip=client_ip(request))
    return _user_payload(user)


@user_router.get("/shares")
def my_shares(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    keyword: str | None = None,
    kind: str | None = None,
    state: str = Query("all", pattern="^(all|active|invalid|deleted)$"),
    user: PortalUser = Depends(current_user),
    db: Session = Depends(get_db),
):
    stmt = select(Share).where(Share.user_id == user.id)
    if kind in {"file", "text"}:
        stmt = stmt.where(Share.kind == kind)
    if keyword:
        like = f"%{keyword.strip()}%"
        stmt = stmt.where(or_(Share.filename.ilike(like), Share.note.ilike(like)))
    stmt = _apply_state(stmt, state)
    total = int(db.scalar(select(func.count()).select_from(stmt.order_by(None).subquery())) or 0)
    rows = db.scalars(
        stmt.order_by(Share.created_at.desc()).limit(size).offset((page - 1) * size)
    ).all()
    return {
        "items": [_user_share_payload(share) for share in rows],
        "total": total,
        "page": page,
        "size": size,
    }


@user_router.get("/pickups")
def my_pickups(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    keyword: str | None = None,
    user: PortalUser = Depends(current_user),
    db: Session = Depends(get_db),
):
    stmt = select(PickupLog).where(PickupLog.picker_user_id == user.id)
    if keyword:
        like = f"%{keyword.strip()}%"
        stmt = stmt.where(PickupLog.filename.ilike(like))
    total = int(db.scalar(select(func.count()).select_from(stmt.subquery())) or 0)
    rows = db.scalars(
        stmt.order_by(PickupLog.created_at.desc()).limit(size).offset((page - 1) * size)
    ).all()
    share_ids = {row.share_id for row in rows}
    shares = (
        {share.id: share for share in db.scalars(select(Share).where(Share.id.in_(share_ids)))}
        if share_ids
        else {}
    )
    items = []
    for row in rows:
        share = shares.get(row.share_id)
        status = share_service.effective_status(share) if share else "destroyed"
        available = status == "active"
        items.append(
            {
                "id": row.id,
                "share_id": row.share_id,
                "kind": row.kind,
                "filename": row.filename,
                "size": row.size,
                "status": status,
                "available": available,
                "code": share_service.code_of(share) if available else None,
                "created_at": row.created_at.isoformat() + "Z",
            }
        )
    return {"items": items, "total": total, "page": page, "size": size}


@user_router.delete("/pickups/{pickup_id}")
def delete_my_pickup(
    pickup_id: int,
    user: PortalUser = Depends(current_user),
    db: Session = Depends(get_db),
):
    row = db.get(PickupLog, pickup_id)
    if row is None or row.picker_user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "记录不存在")
    db.delete(row)
    db.commit()
    return {"deleted": True}


@user_router.get("/logins")
def my_logins(
    limit: int = Query(8, ge=1, le=20),
    user: PortalUser = Depends(current_user),
    db: Session = Depends(get_db),
):
    # 历史记录里 target 可能是邮箱，也可能是用户名（用用户名登录时），两种都要认
    targets = {value for value in (user.email, user.username) if value}
    rows = db.scalars(
        select(AuditLog)
        .where(
            AuditLog.action.in_(["user_login", "login"]),
            AuditLog.target.in_(targets),
        )
        .order_by(AuditLog.created_at.desc())
        .limit(limit)
    ).all()
    return {
        "items": [
            {
                "id": row.id,
                "ip": row.ip,
                "location": lookup_location(row.ip or ""),
                "user_agent": row.user_agent,
                "created_at": row.created_at.isoformat() + "Z",
            }
            for row in rows
        ]
    }


@user_router.post("/email/code")
def send_email_bind_code_api(
    payload: EmailCodeRequest,
    request: Request,
    user: PortalUser = Depends(current_user),
    db: Session = Depends(get_db),
):
    cfg = get_settings(db)
    if not smtp_configured(cfg):
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "邮件服务尚未配置，请联系管理员")
    email = _normalize_email(payload.email)
    if email == user.email:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "新邮箱与当前邮箱相同")
    if db.scalar(select(PortalUser.id).where(PortalUser.email == email)):
        raise HTTPException(status.HTTP_409_CONFLICT, "该邮箱已被其他账号使用")

    ip = client_ip(request)
    if not login_limiter.allow(f"email-bind-ip:{ip}", 10, 3600):
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, "请求过于频繁，请稍后再试")
    if not login_limiter.allow(f"email-bind:{user.id}", 1, 60):
        retry = login_limiter.retry_after(f"email-bind:{user.id}", 1, 60)
        raise HTTPException(
            status.HTTP_429_TOO_MANY_REQUESTS,
            f"验证码发送过于频繁，请 {max(1, retry)} 秒后再试",
        )

    ttl = int(cfg.get("email_code_ttl_minutes") or 10)
    code = f"{secrets.randbelow(1_000_000):06d}"
    db.execute(
        update(EmailCode)
        .where(
            EmailCode.email == email,
            EmailCode.purpose == "change_email",
            EmailCode.consumed.is_(False),
        )
        .values(consumed=True)
    )
    record = EmailCode(
        email=email,
        code_hash=email_code_hash(email, code),
        purpose="change_email",
        expires_at=utcnow() + timedelta(minutes=ttl),
        ip=ip,
    )
    db.add(record)
    db.commit()

    try:
        send_email_bind_code(db, email, code)
    except MailError as exc:
        record.consumed = True
        db.commit()
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, str(exc)) from exc

    audit.log_action(
        db,
        "user_email_code",
        target=email,
        detail="发送更换邮箱验证码",
        ip=ip,
        user_agent=request.headers.get("user-agent", ""),
    )
    return {"sent": True, "expires_in": ttl * 60}


@user_router.patch("/email")
def change_email(
    payload: EmailBindRequest,
    request: Request,
    user: PortalUser = Depends(current_user),
    db: Session = Depends(get_db),
):
    email = _normalize_email(payload.email)
    if email == user.email:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "新邮箱与当前邮箱相同")
    if db.scalar(select(PortalUser.id).where(PortalUser.email == email)):
        raise HTTPException(status.HTTP_409_CONFLICT, "该邮箱已被其他账号使用")

    record = db.scalar(
        select(EmailCode)
        .where(
            EmailCode.email == email,
            EmailCode.purpose == "change_email",
            EmailCode.consumed.is_(False),
        )
        .order_by(EmailCode.created_at.desc())
    )
    if record is None or record.expires_at <= utcnow():
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "验证码已过期，请重新获取")
    if record.attempts >= 5:
        record.consumed = True
        db.commit()
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "验证码错误次数过多，请重新获取")
    if email_code_hash(email, payload.code) != record.code_hash:
        record.attempts += 1
        if record.attempts >= 5:
            record.consumed = True
        db.commit()
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "验证码不正确")

    old_email = user.email
    record.consumed = True
    user.email = email
    user.email_verified_at = utcnow()
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "该邮箱已被其他账号使用") from exc
    audit.log_action(
        db,
        "user_email",
        target=email,
        detail=f"更换登录邮箱（原 {old_email}）",
        ip=client_ip(request),
        user_agent=request.headers.get("user-agent", ""),
    )
    return _user_payload(user)


@user_router.get("/shares/{share_id}/pickups")
def share_pickups(
    share_id: int,
    user: PortalUser = Depends(current_user),
    db: Session = Depends(get_db),
):
    share = db.get(Share, share_id)
    if share is None or share.user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "记录不存在")
    rows = db.scalars(
        select(PickupLog)
        .where(PickupLog.share_id == share.id)
        .order_by(PickupLog.created_at.desc())
        .limit(100)
    ).all()
    return {
        "items": [
            {
                "id": row.id,
                "ip": row.ip,
                "created_at": row.created_at.isoformat() + "Z",
                "user_agent": row.user_agent,
            }
            for row in rows
        ]
    }


@user_router.post("/shares/batch")
def batch_shares(
    payload: ShareBatchRequest,
    request: Request,
    user: PortalUser = Depends(current_user),
    db: Session = Depends(get_db),
):
    rows = db.scalars(
        select(Share).where(Share.user_id == user.id, Share.id.in_(payload.ids))
    ).all()
    affected = 0
    for share in rows:
        if payload.action == "delete":
            if share.status != "deleted":
                share_service.soft_delete(share)
                affected += 1
        elif payload.action == "restore":
            if share.status == "deleted":
                share_service.restore(share)
                affected += 1
        elif payload.action == "destroy":
            if share.status == "active":
                share_service.destroy_content(db, share)
                affected += 1
        elif payload.action == "purge":
            share_service.delete_share(db, share)
            affected += 1
    db.commit()
    audit.log_action(
        db,
        "delete" if payload.action in {"delete", "purge", "destroy"} else "settings",
        target=f"{len(rows)} 条",
        detail=f"批量{payload.action}",
        ip=client_ip(request),
    )
    return {"affected": affected}


@user_router.patch("/shares/{share_id}")
def update_share(
    share_id: int,
    payload: ShareUpdateRequest,
    request: Request,
    user: PortalUser = Depends(current_user),
    db: Session = Depends(get_db),
):
    share = db.get(Share, share_id)
    if share is None or share.user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "记录不存在")
    if share.status == "deleted":
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "回收站中的分享请先恢复")
    if share.status == "destroyed":
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "该分享内容已销毁，无法再修改")
    cfg = get_settings(db)
    if payload.expire_hours is not None:
        hours = payload.expire_hours
        if hours > int(cfg["max_expire_hours"]):
            raise HTTPException(
                status.HTTP_400_BAD_REQUEST, f"有效期不能超过 {cfg['max_expire_hours']} 小时"
            )
        share.expire_at = utcnow() + timedelta(hours=hours) if hours > 0 else None
    if payload.max_downloads is not None:
        limit = int(cfg.get("max_downloads_limit") or 0)
        if limit and payload.max_downloads > limit:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, f"下载次数上限不能超过 {limit}")
        share.max_downloads = payload.max_downloads
    if payload.access_level is not None:
        if payload.access_level == "password" and not (
            payload.access_password or share.access_password_hash
        ):
            raise HTTPException(status.HTTP_400_BAD_REQUEST, "请设置访问密码")
        share.access_level = payload.access_level
        if payload.access_level == "link" and not share.link_key:
            import secrets as _secrets

            share.link_key = _secrets.token_urlsafe(18)
        if payload.access_level != "password":
            share.access_password_hash = None
    if payload.access_password:
        from app.core.security import hash_password

        share.access_password_hash = hash_password(payload.access_password)
        share.access_level = "password"
    if payload.note is not None:
        share.note = payload.note[:255] or None
    if share.status in {"expired", "exhausted", "destroyed"}:
        share.status = "active"
    db.commit()
    audit.log_action(
        db,
        "settings",
        target=share_service.code_of(share),
        detail="用户更新分享设置",
        ip=client_ip(request),
    )
    return _user_share_payload(share)


@user_router.post("/shares/{share_id}/code")
def reset_share_code(
    share_id: int,
    request: Request,
    user: PortalUser = Depends(current_user),
    db: Session = Depends(get_db),
):
    share = db.get(Share, share_id)
    if share is None or share.user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "记录不存在")
    if share.status == "deleted":
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "回收站中的分享请先恢复")
    code = share_service.reset_code(db, share)
    db.commit()
    audit.log_action(db, "settings", target=code, detail="用户重置提取码", ip=client_ip(request))
    return _user_share_payload(share)


@user_router.post("/shares/{share_id}/destroy")
def destroy_share(
    share_id: int,
    request: Request,
    user: PortalUser = Depends(current_user),
    db: Session = Depends(get_db),
):
    share = db.get(Share, share_id)
    if share is None or share.user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "记录不存在")
    share_service.destroy_content(db, share)
    db.commit()
    audit.log_action(
        db,
        "delete",
        target=share_service.code_of(share),
        detail="用户提前销毁分享",
        ip=client_ip(request),
    )
    return {"destroyed": True}


@user_router.get("/stats")
def my_stats(user: PortalUser = Depends(current_user), db: Session = Depends(get_db)):
    cfg = get_settings(db)
    now = utcnow()
    rows = db.scalars(select(Share).where(Share.user_id == user.id)).all()
    active = 0
    files = 0
    texts = 0
    expiring_soon = 0
    for share in rows:
        status = share_service.effective_status(share)
        if status == "active":
            active += 1
            if share.expire_at and share.expire_at <= now + timedelta(days=7):
                expiring_soon += 1
        if share.kind == "text":
            texts += 1
        else:
            files += 1
    pickups_7d = int(
        db.scalar(
            select(func.count())
            .select_from(PickupLog)
            .join(Share, PickupLog.share_id == Share.id)
            .where(Share.user_id == user.id, PickupLog.created_at >= now - timedelta(days=7))
        )
        or 0
    )
    quota_mb = _quota_mb(user, cfg)
    used = share_service.user_used_bytes(db, user.id)
    return {
        "total": len(rows),
        "active": active,
        "expiring_soon": expiring_soon,
        "pickups_7d": pickups_7d,
        "bytes": int(sum(share.size or 0 for share in rows)),
        "downloads": int(sum(share.download_count or 0 for share in rows)),
        "files": files,
        "texts": texts,
        "quota_mb": quota_mb,
        "used_bytes": used,
    }


@user_router.delete("/shares/{share_id}")
def delete_my_share(
    share_id: int,
    request: Request,
    user: PortalUser = Depends(current_user),
    db: Session = Depends(get_db),
):
    share = db.get(Share, share_id)
    if share is None or share.user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "记录不存在")
    share_service.soft_delete(share)
    db.commit()
    audit.log_action(
        db,
        "delete",
        target=share_service.code_of(share),
        detail="用户移入回收站",
        ip=client_ip(request),
    )
    return {"deleted": True}


@user_router.post("/shares/{share_id}/restore")
def restore_my_share(
    share_id: int,
    user: PortalUser = Depends(current_user),
    db: Session = Depends(get_db),
):
    share = db.get(Share, share_id)
    if share is None or share.user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "记录不存在")
    share_service.restore(share)
    db.commit()
    return {"restored": True}


@user_router.delete("/shares/{share_id}/purge")
def purge_my_share(
    share_id: int,
    user: PortalUser = Depends(current_user),
    db: Session = Depends(get_db),
):
    share = db.get(Share, share_id)
    if share is None or share.user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "记录不存在")
    share_service.delete_share(db, share)
    db.commit()
    return {"purged": True}
