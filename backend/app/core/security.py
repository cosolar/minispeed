"""认证与密码学基础能力。

- 管理员口令：scrypt 加盐哈希
- 管理端 JWT：HS256
- 提取码：HMAC-SHA256 索引（用于等值检索）+ Fernet 密文（仅后台展示）
- 存储主密钥：由 SECRET_KEY 经 HKDF 派生，用于包裹每个文件的随机数据密钥
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import os
import secrets
from datetime import datetime, timedelta, timezone
from typing import Any

from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from jose import JWTError, jwt

from app.core.config import settings

_ALGORITHM = "HS256"
_SCRYPT_N = 2**14
_SCRYPT_R = 8
_SCRYPT_P = 1

config_warnings: list[str] = []


def _resolve_master_secret() -> bytes:
    """SECRET_KEY 未设置时，落盘生成一次随机密钥，避免容器重启后数据无法解密。"""
    if settings.secret_key:
        return settings.secret_key.encode("utf-8")

    key_file = settings.data_dir / ".secret_key"
    if key_file.exists():
        config_warnings.append(
            "未设置 MINISPEED_SECRET_KEY，已使用 data/.secret_key 中的本地密钥。"
        )
        return key_file.read_text(encoding="utf-8").strip().encode("utf-8")

    generated = secrets.token_urlsafe(48)
    key_file.write_text(generated, encoding="utf-8")
    try:
        os.chmod(key_file, 0o600)
    except OSError:  # pragma: no cover - Windows 下可能不支持
        pass
    config_warnings.append(
        "未设置 MINISPEED_SECRET_KEY，已自动生成 data/.secret_key。生产环境请显式配置并做好备份。"
    )
    return generated.encode("utf-8")


_MASTER_SECRET = _resolve_master_secret()


def derive_key(purpose: str, length: int = 32) -> bytes:
    hkdf = HKDF(algorithm=hashes.SHA256(), length=length, salt=None, info=purpose.encode())
    return hkdf.derive(_MASTER_SECRET)


_fernet = Fernet(base64.urlsafe_b64encode(derive_key("minispeed/fernet/v1")))
_code_hmac_key = derive_key("minispeed/pickup-code/v1")


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(
        password.encode(), salt=salt, n=_SCRYPT_N, r=_SCRYPT_R, p=_SCRYPT_P, dklen=32
    )
    return "scrypt${}${}${}${}${}".format(
        _SCRYPT_N,
        _SCRYPT_R,
        _SCRYPT_P,
        base64.b64encode(salt).decode(),
        base64.b64encode(digest).decode(),
    )


def verify_password(password: str, stored: str) -> bool:
    try:
        scheme, n, r, p, salt_b64, digest_b64 = stored.split("$")
        if scheme != "scrypt":
            return False
        digest = hashlib.scrypt(
            password.encode(),
            salt=base64.b64decode(salt_b64),
            n=int(n),
            r=int(r),
            p=int(p),
            dklen=len(base64.b64decode(digest_b64)),
        )
        return hmac.compare_digest(digest, base64.b64decode(digest_b64))
    except (ValueError, TypeError):
        return False


def create_user_token(subject: str, extra: dict[str, Any] | None = None) -> str:
    now = datetime.now(timezone.utc)
    payload: dict[str, Any] = {
        "sub": subject,
        "iat": now,
        "exp": now + timedelta(minutes=settings.access_token_expire_minutes),
        "typ": "user",
    }
    if extra:
        payload.update(extra)
    return jwt.encode(payload, derive_key("minispeed/jwt/v1"), algorithm=_ALGORITHM)


def decode_user_token(token: str) -> dict[str, Any] | None:
    try:
        payload = jwt.decode(token, derive_key("minispeed/jwt/v1"), algorithms=[_ALGORITHM])
    except JWTError:
        return None
    if payload.get("typ") != "user":
        return None
    return payload


def email_code_hash(email: str, code: str) -> str:
    key = derive_key("minispeed/email-code/v1")
    return hmac.new(key, f"{email.strip().lower()}:{code}".encode(), hashlib.sha256).hexdigest()


def encrypt_secret(value: str) -> str:
    return _fernet.encrypt(value.encode()).decode()


def decrypt_secret(value: str | None) -> str:
    if not value:
        return ""
    try:
        return _fernet.decrypt(value.encode()).decode()
    except Exception:  # pragma: no cover - 密钥轮换或数据损坏
        return ""


def create_download_ticket(share_id: int, share_type: str) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(share_id),
        "typ": "download",
        "st": share_type,
        "iat": now,
        "exp": now + timedelta(seconds=settings.download_ticket_ttl_seconds),
        "jti": secrets.token_hex(8),
    }
    return jwt.encode(payload, derive_key("minispeed/download-ticket/v1"), algorithm=_ALGORITHM)


def decode_download_ticket(token: str) -> dict[str, Any] | None:
    try:
        payload = jwt.decode(
            token, derive_key("minispeed/download-ticket/v1"), algorithms=[_ALGORITHM]
        )
    except JWTError:
        return None
    if payload.get("typ") != "download":
        return None
    return payload


def pickup_code_index(code: str) -> str:
    """提取码的确定性索引，数据库泄露也无法反推明文。"""
    return hmac.new(_code_hmac_key, code.upper().encode(), hashlib.sha256).hexdigest()


def encrypt_pickup_code(code: str) -> str:
    return _fernet.encrypt(code.encode()).decode()


def decrypt_pickup_code(token: str) -> str:
    try:
        return _fernet.decrypt(token.encode()).decode()
    except Exception:  # pragma: no cover - 密钥轮换或数据损坏
        return "******"
