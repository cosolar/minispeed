"""FastAPI 依赖项。"""

from __future__ import annotations

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.ratelimit import client_ip
from app.core.security import decode_user_token
from app.models import PortalUser

bearer = HTTPBearer(auto_error=False)


def get_client_ip(request: Request) -> str:
    return client_ip(request)


def current_admin(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
    db: Session = Depends(get_db),
) -> PortalUser:
    """后台接口鉴权：与前台共用登录令牌，额外要求 is_admin 标记。"""
    if credentials is None or not credentials.credentials:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "请先登录")
    payload = decode_user_token(credentials.credentials)
    if not payload:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "登录状态已失效，请重新登录")
    admin = db.get(PortalUser, int(payload.get("sub", 0)))
    if admin is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "账号不存在")
    if admin.status != "active":
        raise HTTPException(status.HTTP_403_FORBIDDEN, "账号已被禁用")
    if not admin.is_admin:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "当前账号没有管理员权限")
    return admin


def current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
    db: Session = Depends(get_db),
) -> PortalUser:
    if credentials is None or not credentials.credentials:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "请先登录")
    payload = decode_user_token(credentials.credentials)
    if not payload:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "登录状态已失效，请重新登录")
    user = db.get(PortalUser, int(payload.get("sub", 0)))
    if user is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "账号不存在")
    if user.status != "active":
        raise HTTPException(status.HTTP_403_FORBIDDEN, "账号已被禁用")
    return user


def optional_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
    db: Session = Depends(get_db),
) -> PortalUser | None:
    """匿名上传允许通过；携带有效用户令牌时把分享关联到用户历史。"""
    if credentials is None or not credentials.credentials:
        return None
    payload = decode_user_token(credentials.credentials)
    if not payload:
        return None
    user = db.get(PortalUser, int(payload.get("sub", 0)))
    return user if user is not None and user.status == "active" else None
