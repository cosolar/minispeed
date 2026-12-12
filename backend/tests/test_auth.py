"""前台账号链路：邮箱验证码注册、登录、个人历史与管理端用户状态。"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture(scope="module")
def admin_headers(client):
    response = client.post(
        "/api/v1/admin/auth/login",
        json={"username": "admin", "password": "TestPass123!"},
    )
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def _enable_registration(client, admin_headers, enabled: bool):
    response = client.put(
        "/api/v1/admin/settings",
        headers=admin_headers,
        json={"allow_registration": enabled},
    )
    assert response.status_code == 200, response.text


def test_registration_closed_by_default(client):
    response = client.post(
        "/api/v1/auth/email/code", json={"email": "closed@example.com"}
    )
    assert response.status_code == 403


def test_register_login_history_and_disable(client, admin_headers, monkeypatch):
    from app.api import user as user_api

    monkeypatch.setattr(user_api, "smtp_configured", lambda cfg: True)
    monkeypatch.setattr(user_api, "send_verification_code", lambda db, email, code: None)
    monkeypatch.setattr(user_api.secrets, "randbelow", lambda n: 123456)
    _enable_registration(client, admin_headers, True)
    email = "flow-user@example.com"

    sent = client.post("/api/v1/auth/email/code", json={"email": email})
    assert sent.status_code == 200, sent.text

    registered = client.post(
        "/api/v1/auth/register",
        json={"email": email, "code": "123456", "password": "FlowPass123!", "nickname": "Flow"},
    )
    assert registered.status_code == 200, registered.text
    token = registered.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    me = client.get("/api/v1/auth/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["email"] == email
    assert me.json()["nickname"] == "Flow"

    uploaded = client.post(
        "/api/v1/upload/text",
        headers=headers,
        json={"content": "登录用户的私有历史", "expire_hours": 24},
    )
    assert uploaded.status_code == 200, uploaded.text
    code = uploaded.json()["share"]["code"]

    history = client.get("/api/v1/user/shares", headers=headers)
    assert history.status_code == 200
    assert any(item["code"] == code for item in history.json()["items"])

    changed = client.post(
        "/api/v1/auth/password",
        headers=headers,
        json={"old_password": "FlowPass123!", "new_password": "FlowPass456!"},
    )
    assert changed.status_code == 200, changed.text

    relogin = client.post(
        "/api/v1/auth/login", json={"email": email, "password": "FlowPass456!"}
    )
    assert relogin.status_code == 200, relogin.text

    listing = client.get("/api/v1/admin/users", headers=admin_headers)
    assert listing.status_code == 200
    target = next(item for item in listing.json()["items"] if item["email"] == email)
    assert target["share_count"] >= 1

    disabled = client.post(
        f"/api/v1/admin/users/{target['id']}/status", headers=admin_headers, json={"status": "disabled"}
    )
    assert disabled.status_code == 200, disabled.text
    blocked = client.post(
        "/api/v1/auth/login", json={"email": email, "password": "FlowPass456!"}
    )
    assert blocked.status_code == 403

    _enable_registration(client, admin_headers, False)


def test_smtp_password_is_encrypted_and_not_exposed(client, admin_headers):
    response = client.put(
        "/api/v1/admin/settings",
        headers=admin_headers,
        json={
            "smtp_enabled": True,
            "smtp_host": "smtp.example.com",
            "smtp_username": "mailer@example.com",
            "smtp_password": "super-secret-token",
        },
    )
    assert response.status_code == 200, response.text
    view = client.get("/api/v1/admin/settings", headers=admin_headers).json()
    assert view["smtp_password_set"] is True
    assert "smtp_password" not in view
    assert "smtp_password_enc" not in view

    from app.core.database import SessionLocal
    from app.models import Setting

    with SessionLocal() as db:
        row = db.get(Setting, "smtp_password_enc")
        assert row is not None
        assert "super-secret-token" not in row.value

    client.put(
        "/api/v1/admin/settings",
        headers=admin_headers,
        json={"smtp_enabled": False, "smtp_host": "", "smtp_username": ""},
    )
