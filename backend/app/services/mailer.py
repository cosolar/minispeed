"""SMTP 邮件发送：验证码、邮箱变更与后台测试邮件。"""

from __future__ import annotations

import logging
import smtplib
import ssl
from datetime import datetime
from email.header import Header
from email.mime.image import MIMEImage
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.utils import formataddr
from html import escape
from pathlib import Path
from string import Template

from sqlalchemy.orm import Session

from app.core.security import decrypt_secret
from app.services.settings import get_settings

logger = logging.getLogger("minispeed.mailer")

# 站点 logo（从官网 logo 渲染出的透明 PNG），以 CID 内嵌进邮件，避免依赖外链
_LOGO_PATH = Path(__file__).resolve().parents[1] / "assets" / "logo.png"
_LOGO_CID = "minispeed-logo"
_LOGO_IMG = (
    f'<img src="cid:{_LOGO_CID}" width="30" height="30" alt="" '
    'style="display:block;width:30px;height:30px;border:0;outline:none;text-decoration:none;" />'
)
_LOGO_FALLBACK = Template(
    '<div style="width:30px;height:30px;border-radius:50%;background-color:#1a8683;'
    'color:#ffffff;font-size:14px;font-weight:700;text-align:center;line-height:30px;">$letter</div>'
)


def _logo_bytes() -> bytes | None:
    try:
        return _LOGO_PATH.read_bytes()
    except OSError:
        return None


class MailError(Exception):
    pass


def smtp_configured(cfg: dict) -> bool:
    return bool(
        cfg.get("smtp_enabled")
        and str(cfg.get("smtp_host") or "").strip()
        and (cfg.get("smtp_from_email") or cfg.get("smtp_username"))
    )


def _send(
    cfg: dict,
    to_email: str,
    subject: str,
    text: str,
    html: str | None = None,
    logo: bytes | None = None,
) -> None:
    if not smtp_configured(cfg):
        raise MailError("邮件服务尚未配置，请联系管理员")
    host = str(cfg.get("smtp_host") or "").strip()
    port = int(cfg.get("smtp_port") or 465)
    security = str(cfg.get("smtp_security") or "ssl")
    username = str(cfg.get("smtp_username") or "").strip()
    password = decrypt_secret(cfg.get("smtp_password_enc"))
    from_email = str(cfg.get("smtp_from_email") or username).strip()
    from_name = str(cfg.get("smtp_from_name") or cfg.get("site_name") or "极简快传").strip()

    # multipart/related 包裹 multipart/alternative，验证码正文与 CID 内嵌 logo 同处一封邮件
    related = MIMEMultipart("related")
    alternative = MIMEMultipart("alternative")
    alternative.attach(MIMEText(text, "plain", "utf-8"))
    if html:
        alternative.attach(MIMEText(html, "html", "utf-8"))
    related.attach(alternative)
    if logo:
        image = MIMEImage(logo, _subtype="png")
        image.add_header("Content-ID", f"<{_LOGO_CID}>")
        image.add_header("Content-Disposition", "inline", filename="logo.png")
        related.attach(image)

    related["Subject"] = Header(subject, "utf-8")
    related["From"] = formataddr((from_name, from_email))
    related["To"] = to_email

    context = ssl.create_default_context()
    try:
        if security == "ssl":
            with smtplib.SMTP_SSL(host, port, timeout=12, context=context) as smtp:
                if username:
                    smtp.login(username, password)
                smtp.send_message(related)
        else:
            with smtplib.SMTP(host, port, timeout=12) as smtp:
                smtp.ehlo()
                if security == "starttls":
                    smtp.starttls(context=context)
                    smtp.ehlo()
                if username:
                    smtp.login(username, password)
                smtp.send_message(related)
    except (smtplib.SMTPException, OSError, TimeoutError) as exc:
        logger.warning("SMTP 发送失败 host=%s port=%s: %s", host, port, exc)
        raise MailError("邮件发送失败，请检查 SMTP 配置") from exc


_EMAIL_SHELL = Template(
    """<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <meta name="color-scheme" content="light" />
  <title>$title</title>
</head>
<body style="margin:0;padding:0;background-color:#f4f9f8;">
  <div style="display:none;max-height:0;overflow:hidden;opacity:0;color:transparent;">$preheader</div>
  <table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background-color:#f4f9f8;">
    <tr>
      <td align="center" style="padding:40px 16px;">
        <table role="presentation" width="100%" cellpadding="0" cellspacing="0"
               style="max-width:600px;background:#ffffff;border:1px solid #e8f1ef;border-radius:10px;">
          <tr>
            <td style="padding:34px 36px 30px;font-family:-apple-system,BlinkMacSystemFont,'PingFang SC','Microsoft YaHei',sans-serif;">
              <div style="font-size:10.5px;letter-spacing:1.8px;color:#a3b3b0;">$kicker</div>
              <div style="font-size:22px;font-weight:700;color:#1b2b29;letter-spacing:-0.2px;margin-top:15px;">$title</div>
              <div style="font-size:13.5px;line-height:1.95;color:#4f6462;margin-top:12px;">$intro</div>

              $body

              <div style="font-size:12.5px;line-height:2;color:#7b918e;margin-top:20px;">$notes</div>

              <div style="height:1px;line-height:1px;font-size:0;background-color:#eef4f2;margin:26px 0 22px;">&nbsp;</div>

              <table role="presentation" cellpadding="0" cellspacing="0" align="center">
                <tr>
                  <td valign="middle">$logo</td>
                  <td valign="middle" style="padding-left:8px;font-size:16px;font-weight:700;color:#1b2b29;letter-spacing:0.2px;">$site</td>
                </tr>
              </table>
              <div style="text-align:center;font-size:11.5px;color:#9fb0ad;line-height:1.9;margin-top:10px;">$tagline</div>
              <div style="text-align:center;font-size:11.5px;color:#aec0bd;line-height:1.9;">本邮件由系统自动发送，请勿直接回复。</div>
            </td>
          </tr>
        </table>
        <div style="max-width:600px;margin:12px auto 0;text-align:center;font-size:11px;color:#b3c5c2;">© $year $site</div>
      </td>
    </tr>
  </table>
</body>
</html>"""
)

_CODE_BLOCK = Template(
    """<div style="margin:22px 0 0;padding:30px 16px;border:1px dashed #cfe3df;border-radius:10px;background-color:#fbfdfc;text-align:center;">
                <div style="font-size:36px;font-weight:700;color:#1a8683;letter-spacing:12px;padding-left:12px;font-family:-apple-system,BlinkMacSystemFont,'PingFang SC','Microsoft YaHei',sans-serif;">$code</div>
              </div>"""
)

_TEST_BLOCK = """<div style="margin:22px 0 0;padding:24px 20px;border:1px dashed #cfe3df;border-radius:10px;background-color:#fbfdfc;text-align:center;">
                <div style="font-size:15px;font-weight:700;color:#1a8683;">✓ 邮件服务已就绪</div>
                <div style="font-size:12.5px;line-height:1.9;color:#4f6462;margin-top:8px;">SMTP 配置校验通过，验证码邮件可以正常投递到用户邮箱。</div>
              </div>"""


def _highlight(value: str) -> str:
    return f'<strong style="color:#1a8683;font-weight:600;">{escape(value)}</strong>'


def _render_email(
    *,
    site: str,
    tagline: str,
    kicker: str,
    title: str,
    intro: str,
    body: str,
    notes: str,
    preheader: str,
) -> str:
    return _EMAIL_SHELL.substitute(
        site=escape(site),
        logo=_LOGO_IMG if _LOGO_PATH.is_file() else _LOGO_FALLBACK.substitute(
            letter=escape(site[:1] or "M")
        ),
        tagline=escape(tagline),
        kicker=escape(kicker),
        title=escape(title),
        intro=intro,
        body=body,
        notes=notes,
        preheader=escape(preheader),
        year=str(datetime.now().year),
    )


def _code_body(code: str) -> str:
    return _CODE_BLOCK.substitute(code=escape(code))


def send_verification_code(db: Session, to_email: str, code: str) -> None:
    cfg = get_settings(db)
    minutes = int(cfg.get("email_code_ttl_minutes") or 10)
    site = str(cfg.get("site_name") or "极简快传")
    subject = f"【{site}】注册验证码：{code}"
    text = (
        f"你正在注册 {site}，验证码为：{code}\n\n"
        f"验证码 {minutes} 分钟内有效，请勿转发给他人。\n"
        "如果这不是你的操作，请忽略此邮件。"
    )
    html = _render_email(
        site=site,
        tagline=str(cfg.get("site_subtitle") or ""),
        kicker=f"{site} · 账号验证",
        title="注册验证码",
        intro=(
            f"你正在使用 {_highlight(to_email)} 注册「{escape(site)}」账号。"
            "把下面这 6 位数字填回注册页面，即可完成注册。"
        ),
        body=_code_body(code),
        notes=(
            f'<strong style="color:#3f5654;">验证码 {minutes} 分钟内有效</strong>，填写成功后立即失效。<br />'
            f"{escape(site)} 不会通过电话、聊天软件或邮件向你索要验证码。<br />"
            "如果这不是你的本人操作，请忽略本邮件，账号不会被创建。"
        ),
        preheader=f"你的 {site} 注册验证码是 {code}，{minutes} 分钟内有效。",
    )
    _send(cfg, to_email, subject, text, html, logo=_logo_bytes())


def send_email_bind_code(db: Session, to_email: str, code: str) -> None:
    """更换登录邮箱时，向新邮箱发送验证码。"""
    cfg = get_settings(db)
    minutes = int(cfg.get("email_code_ttl_minutes") or 10)
    site = str(cfg.get("site_name") or "极简快传")
    subject = f"【{site}】更换邮箱验证码：{code}"
    text = (
        f"你正在把 {site} 账号绑定到该邮箱，验证码为：{code}\n\n"
        f"验证码 {minutes} 分钟内有效。如果这不是你的操作，请忽略此邮件。"
    )
    html = _render_email(
        site=site,
        tagline=str(cfg.get("site_subtitle") or ""),
        kicker=f"{site} · 邮箱变更",
        title="更换登录邮箱",
        intro=(
            f"你正在把「{escape(site)}」账号绑定到 {_highlight(to_email)}。"
            "把下面这 6 位数字填回个人中心，即可完成更换。"
        ),
        body=_code_body(code),
        notes=(
            f'<strong style="color:#3f5654;">验证码 {minutes} 分钟内有效</strong>，验证通过后旧邮箱立即失效。<br />'
            "更换后需要使用新邮箱登录，请提前确认新邮箱可以正常收信。<br />"
            "如果这不是你的本人操作，请忽略本邮件，账号不会被修改。"
        ),
        preheader=f"你的更换邮箱验证码是 {code}，{minutes} 分钟内有效。",
    )
    _send(cfg, to_email, subject, text, html, logo=_logo_bytes())


def send_login_code(db: Session, to_email: str, code: str) -> None:
    """密码多次错误后，改用邮箱验证码登录时下发的验证码。"""
    cfg = get_settings(db)
    minutes = int(cfg.get("email_code_ttl_minutes") or 10)
    site = str(cfg.get("site_name") or "极简快传")
    subject = f"【{site}】登录验证码：{code}"
    text = (
        f"你正在使用邮箱验证码登录 {site}，验证码为：{code}\n\n"
        f"验证码 {minutes} 分钟内有效，请勿转发给他人。\n"
        "如果这不是你的操作，请忽略此邮件，并尽快修改密码。"
    )
    html = _render_email(
        site=site,
        tagline=str(cfg.get("site_subtitle") or ""),
        kicker=f"{site} · 账号验证",
        title="登录验证码",
        intro=(
            f"你正在登录「{escape(site)}」账号 {_highlight(to_email)}。"
            "把下面这 6 位数字填回登录页面，即可直接进入平台。"
        ),
        body=_code_body(code),
        notes=(
            f'<strong style="color:#3f5654;">验证码 {minutes} 分钟内有效</strong>，验证通过后立即失效。<br />'
            "验证通过后，你可以直接在页面里重置密码，无需输入原密码。<br />"
            "如果这不是你的本人操作，请忽略本邮件，并尽快修改账号密码。"
        ),
        preheader=f"你的 {site} 登录验证码是 {code}，{minutes} 分钟内有效。",
    )
    _send(cfg, to_email, subject, text, html, logo=_logo_bytes())


def send_test_email(db: Session, to_email: str) -> None:
    cfg = get_settings(db)
    site = str(cfg.get("site_name") or "极简快传")
    _send(
        cfg,
        to_email,
        f"【{site}】邮件服务测试",
        f"这是一封来自 {site} 的测试邮件。\n\nSMTP 配置已生效，可以用于发送注册验证码。",
        _render_email(
            site=site,
            tagline=str(cfg.get("site_subtitle") or ""),
            kicker=f"{site} · 服务状态",
            title="邮件服务测试",
            intro=f"这是一封来自「{escape(site)}」的测试邮件，用来确认后台 SMTP 配置是否可用。",
            body=_TEST_BLOCK,
            notes=(
                "收到本邮件说明 SMTP 发件配置已生效，验证码邮件可以正常投递。<br />"
                "如果用户收不到验证码，请检查垃圾邮件目录或 SPF / DKIM 配置。<br />"
                "本邮件仅在后台手动触发，不会发送给普通用户。"
            ),
            preheader=f"{site} 邮件服务测试，SMTP 配置已生效。",
        ),
        logo=_logo_bytes(),
    )
