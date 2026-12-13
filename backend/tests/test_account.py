"""个人中心接口：统计、取件记录、登录记录、资料与邮箱更换。"""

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


def _register(client, monkeypatch, email: str, nickname: str) -> dict:
    from app.api import user as user_api

    monkeypatch.setattr(user_api, "smtp_configured", lambda cfg: True)
    monkeypatch.setattr(user_api, "send_verification_code", lambda db, email, code: None)
    monkeypatch.setattr(user_api.secrets, "randbelow", lambda n: 123456)
    assert client.post("/api/v1/auth/email/code", json={"email": email}).status_code == 200
    response = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "code": "123456",
            "password": "AccountPass123!",
            "nickname": nickname,
        },
    )
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def test_account_center(client, admin_headers, monkeypatch):
    from app.api import user as user_api

    _enable_registration(client, admin_headers, True)
    headers = _register(client, monkeypatch, "account-user@example.com", "账号中心")

    # 重新登录一次，登录记录才会写入审计日志
    assert (
        client.post(
            "/api/v1/auth/login",
            json={"email": "account-user@example.com", "password": "AccountPass123!"},
        ).status_code
        == 200
    )

    stats = client.get("/api/v1/user/stats", headers=headers)
    assert stats.status_code == 200, stats.text
    assert "expiring_soon" in stats.json() and "pickups_7d" in stats.json()

    profile = client.patch("/api/v1/user/profile", headers=headers, json={"avatar_color": "sakura"})
    assert profile.status_code == 200, profile.text
    assert profile.json()["avatar_color"] == "sakura"

    logins = client.get("/api/v1/user/logins", headers=headers)
    assert logins.status_code == 200, logins.text
    assert logins.json()["items"], "应至少有本次登录记录"
    assert logins.json()["items"][0]["created_at"]

    created = client.post(
        "/api/v1/upload/text",
        headers=headers,
        json={"content": "取件记录测试", "expire_hours": 24},
    )
    assert created.status_code == 200, created.text
    code = created.json()["share"]["code"]

    picked = client.post("/api/v1/pickup", headers=headers, json={"code": code})
    assert picked.status_code == 200, picked.text

    pickups = client.get("/api/v1/user/pickups", headers=headers)
    assert pickups.status_code == 200, pickups.text
    items = pickups.json()["items"]
    assert items and items[0]["available"] is True and items[0]["code"] == code

    searched = client.get("/api/v1/user/pickups?keyword=不存在", headers=headers)
    assert searched.status_code == 200
    assert searched.json()["items"] == []

    removed = client.delete(f"/api/v1/user/pickups/{items[0]['id']}", headers=headers)
    assert removed.status_code == 200, removed.text
    assert client.get("/api/v1/user/pickups", headers=headers).json()["items"] == []

    # 更换邮箱：验证码发送到新邮箱，通过后即可用新邮箱登录
    monkeypatch.setattr(user_api, "smtp_configured", lambda cfg: True)
    monkeypatch.setattr(user_api, "send_email_bind_code", lambda db, email, code: None)
    monkeypatch.setattr(user_api.secrets, "randbelow", lambda n: 654321)
    sent = client.post(
        "/api/v1/user/email/code", headers=headers, json={"email": "account-new@example.com"}
    )
    assert sent.status_code == 200, sent.text

    changed = client.patch(
        "/api/v1/user/email",
        headers=headers,
        json={"email": "account-new@example.com", "code": "654321"},
    )
    assert changed.status_code == 200, changed.text
    assert changed.json()["email"] == "account-new@example.com"

    relogin = client.post(
        "/api/v1/auth/login",
        json={"email": "account-new@example.com", "password": "AccountPass123!"},
    )
    assert relogin.status_code == 200, relogin.text

    # 用用户名登录时，登录记录也必须能查到（历史记录 target 存的是用户名）
    admin_login = client.post(
        "/api/v1/auth/login", json={"email": "admin", "password": "TestPass123!"}
    )
    assert admin_login.status_code == 200, admin_login.text
    admin_logins = client.get(
        "/api/v1/user/logins",
        headers={"Authorization": f"Bearer {admin_login.json()['access_token']}"},
    )
    assert admin_logins.status_code == 200, admin_logins.text
    assert admin_logins.json()["items"], "用户名登录后应有登录记录"
    assert admin_logins.json()["items"][0]["user_agent"]

    _enable_registration(client, admin_headers, False)
