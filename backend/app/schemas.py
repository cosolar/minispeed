"""请求/响应模型。"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, field_validator


class UploadInitRequest(BaseModel):
    filename: str = Field(min_length=1, max_length=255)
    size: int = Field(ge=1)
    sha256: str | None = Field(default=None, max_length=64)
    expire_hours: int | None = Field(default=None, ge=0, le=8760)
    max_downloads: int = Field(default=0, ge=0, le=1000)
    password: str | None = Field(default=None, max_length=128)
    access_level: Literal["code", "link", "password"] = "code"
    access_password: str | None = Field(default=None, max_length=128)
    note: str | None = Field(default=None, max_length=255)

    @field_validator("sha256")
    @classmethod
    def _sha(cls, value: str | None) -> str | None:
        if value is None or value == "":
            return None
        value = value.lower()
        if len(value) != 64 or any(ch not in "0123456789abcdef" for ch in value):
            raise ValueError("sha256 格式不正确")
        return value


class TextShareRequest(BaseModel):
    content: str = Field(min_length=1)
    expire_hours: int | None = Field(default=None, ge=0, le=8760)
    max_downloads: int = Field(default=0, ge=0, le=1000)
    password: str | None = Field(default=None, max_length=128)
    access_level: Literal["code", "link", "password"] = "code"
    access_password: str | None = Field(default=None, max_length=128)


class UploadCompleteRequest(BaseModel):
    sha256: str | None = Field(default=None, max_length=64)
    note: str | None = Field(default=None, max_length=255)


class PickupRequest(BaseModel):
    code: str = Field(min_length=1, max_length=16)
    password: str | None = Field(default=None, max_length=128)
    link_key: str | None = Field(default=None, max_length=64)


class AdminLoginRequest(BaseModel):
    username: str = Field(min_length=1, max_length=64)
    password: str = Field(min_length=1, max_length=128)


class EmailCodeRequest(BaseModel):
    email: str = Field(
        min_length=3, max_length=255, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$"
    )


class UserRegisterRequest(BaseModel):
    email: str = Field(
        min_length=3, max_length=255, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$"
    )
    code: str = Field(min_length=6, max_length=6)
    password: str = Field(min_length=8, max_length=128)
    nickname: str | None = Field(default=None, max_length=32)


class UserLoginRequest(BaseModel):
    # 统一登录：可填邮箱，也可填用户名（管理员账号使用用户名登录）
    email: str = Field(min_length=2, max_length=255)
    password: str = Field(min_length=1, max_length=128)


class UserPasswordChangeRequest(BaseModel):
    old_password: str = Field(min_length=1, max_length=128)
    new_password: str = Field(min_length=8, max_length=128)


class LoginEmailCodeRequest(BaseModel):
    # 密码连续错误后改用邮箱验证码登录：账号可填邮箱或用户名
    account: str = Field(min_length=2, max_length=255)


class LoginEmailRequest(BaseModel):
    account: str = Field(min_length=2, max_length=255)
    code: str = Field(min_length=6, max_length=6)


class PasswordResetRequest(BaseModel):
    # 邮箱验证码登录后拿到的一次性凭证，免原密码重置
    ticket: str = Field(min_length=16, max_length=128)
    new_password: str = Field(min_length=8, max_length=128)


class ForgotPasswordRequest(BaseModel):
    # 忘记密码：邮箱验证码校验通过后直接重设
    account: str = Field(min_length=2, max_length=255)
    code: str = Field(min_length=6, max_length=6)
    new_password: str = Field(min_length=8, max_length=128)


class UserStatusRequest(BaseModel):
    status: Literal["active", "disabled"]


class AdminUserPasswordReset(BaseModel):
    new_password: str = Field(min_length=8, max_length=128)


class SmtpTestRequest(BaseModel):
    to: str = Field(min_length=3, max_length=255, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class SettingsUpdateRequest(BaseModel):
    site_name: str | None = Field(default=None, max_length=64)
    site_subtitle: str | None = Field(default=None, max_length=128)
    site_description: str | None = Field(default=None, max_length=500)
    announcement: str | None = Field(default=None, max_length=500)
    max_file_size_mb: int | None = Field(default=None, ge=1, le=1024 * 1024)
    folder_max_files: int | None = Field(default=None, ge=0, le=2000)
    default_expire_hours: int | None = Field(default=None, ge=0, le=8760)
    max_expire_hours: int | None = Field(default=None, ge=1, le=8760)
    allow_permanent: bool | None = None
    default_max_downloads: int | None = Field(default=None, ge=0, le=1000)
    max_downloads_limit: int | None = Field(default=None, ge=0, le=1000)
    allow_text: bool | None = None
    text_max_chars: int | None = Field(default=None, ge=100, le=2_000_000)
    allow_guest_upload: bool | None = None
    upload_password: str | None = Field(default=None, max_length=128)
    upload_rate_limit: int | None = Field(default=None, ge=0, le=10000)
    pickup_max_attempts: int | None = Field(default=None, ge=0, le=1000)
    pickup_lock_minutes: int | None = Field(default=None, ge=1, le=1440)
    storage_quota_gb: int | None = Field(default=None, ge=0, le=1024 * 1024)
    cleanup_enabled: bool | None = None
    cleanup_interval_minutes: int | None = Field(default=None, ge=1, le=1440)
    record_retention_days: int | None = Field(default=None, ge=1, le=3650)
    audit_retention_days: int | None = Field(default=None, ge=1, le=3650)
    allow_registration: bool | None = None
    email_code_ttl_minutes: int | None = Field(default=None, ge=1, le=60)
    smtp_enabled: bool | None = None
    smtp_host: str | None = Field(default=None, max_length=255)
    smtp_port: int | None = Field(default=None, ge=1, le=65535)
    smtp_username: str | None = Field(default=None, max_length=255)
    smtp_password: str | None = Field(default=None, max_length=255)
    smtp_from_name: str | None = Field(default=None, max_length=100)
    smtp_from_email: str | None = Field(default=None, max_length=255)
    smtp_security: Literal["ssl", "starttls", "none"] | None = None
    expire_presets: str | None = Field(default=None, max_length=100)
    portal_width_mode: Literal["fixed", "full"] | None = None
    portal_width_px: int | None = Field(default=None, ge=960, le=1920)
    glass_blur: int | None = Field(default=None, ge=0, le=60)
    glass_opacity: int | None = Field(default=None, ge=10, le=100)
    glass_saturation: int | None = Field(default=None, ge=80, le=240)
    portal_theme: Literal["teal", "ocean", "sunset", "violet", "sakura"] | None = None
    hero_bg_teal: str | None = Field(default=None, max_length=500)
    hero_bg_ocean: str | None = Field(default=None, max_length=500)
    hero_bg_sunset: str | None = Field(default=None, max_length=500)
    hero_bg_violet: str | None = Field(default=None, max_length=500)
    hero_bg_sakura: str | None = Field(default=None, max_length=500)
    pickup_code_type: Literal["alnum", "numeric"] | None = None
    blocked_extensions: str | None = Field(default=None, max_length=1000)
    allowed_extensions: str | None = Field(default=None, max_length=1000)
    default_user_quota_mb: int | None = Field(default=None, ge=0, le=1024 * 1024)
    recycle_retention_days: int | None = Field(default=None, ge=1, le=365)


class ExtendRequest(BaseModel):
    hours: int = Field(gt=0, le=8760)


class BlobDeleteRequest(BaseModel):
    force: bool = False


class AdminCreateRequest(BaseModel):
    username: str = Field(min_length=3, max_length=64)
    password: str = Field(min_length=8, max_length=128)
    role: Literal["admin"] = "admin"


class ProfileUpdateRequest(BaseModel):
    nickname: str | None = Field(default=None, max_length=32)
    avatar_color: str | None = Field(
        default=None, pattern="^(teal|ocean|sunset|violet|sakura)$"
    )


class EmailBindRequest(BaseModel):
    email: str = Field(
        min_length=3, max_length=255, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$"
    )
    code: str = Field(min_length=6, max_length=6)


class ShareUpdateRequest(BaseModel):
    expire_hours: int | None = Field(default=None, ge=0, le=8760)
    max_downloads: int | None = Field(default=None, ge=0, le=1000)
    access_level: Literal["code", "link", "password"] | None = None
    access_password: str | None = Field(default=None, max_length=128)
    note: str | None = Field(default=None, max_length=255)


class ShareBatchRequest(BaseModel):
    ids: list[int] = Field(min_length=1, max_length=200)
    action: Literal["delete", "restore", "purge", "destroy"]


class AdminShareBatchRequest(BaseModel):
    ids: list[int] = Field(min_length=1, max_length=200)
    action: Literal["delete", "destroy", "expire"]


class UserQuotaRequest(BaseModel):
    quota_mb: int = Field(ge=0, le=1024 * 1024)
