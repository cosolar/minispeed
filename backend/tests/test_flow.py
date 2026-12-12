"""端到端接口测试：上传 → 取件 → 下载 → 后台管理 → 清理。"""

from __future__ import annotations

import hashlib
import os
import random
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.core.database import SessionLocal
from app.main import app
from app.models import utcnow
from app.services import cleanup, share as share_service


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture(scope="module")
def token(client):
    response = client.post(
        "/api/v1/admin/auth/login",
        json={"username": "admin", "password": "TestPass123!"},
    )
    assert response.status_code == 200, response.text
    return response.json()["access_token"]


def auth(token):
    return {"Authorization": f"Bearer {token}"}


def make_payload(size: int) -> bytes:
    random.seed(size)
    return bytes(random.getrandbits(8) for _ in range(size))


def test_site(client):
    response = client.get("/api/v1/site")
    assert response.status_code == 200
    data = response.json()
    assert data["settings"]["site_name"]
    assert data["settings"]["max_file_size_mb"] == 32


def test_login_rejects_bad_password(client):
    response = client.post(
        "/api/v1/admin/auth/login", json={"username": "admin", "password": "wrong-pass"}
    )
    assert response.status_code == 401


def test_upload_pickup_download(client):
    payload = make_payload(2 * 1024 * 1024 + 12345)
    digest = hashlib.sha256(payload).hexdigest()

    init = client.post(
        "/api/v1/upload/init",
        json={
            "filename": "../../秘密 报告.bin",
            "size": len(payload),
            "sha256": digest,
            "expire_hours": 6,
            "max_downloads": 2,
        },
    )
    assert init.status_code == 200, init.text
    data = init.json()
    assert data["instant"] is False
    assert data["total_chunks"] == 3
    upload_id = data["upload_id"]

    chunk_size = data["chunk_size"]
    for index in range(data["total_chunks"]):
        part = payload[index * chunk_size : (index + 1) * chunk_size]
        response = client.put(f"/api/v1/upload/{upload_id}/chunk/{index}", content=part)
        assert response.status_code == 200, response.text

    status = client.get(f"/api/v1/upload/{upload_id}")
    assert len(status.json()["uploaded_chunks"]) == 3

    complete = client.post(f"/api/v1/upload/{upload_id}/complete", json={})
    assert complete.status_code == 200, complete.text
    share = complete.json()["share"]
    assert share["filename"] == "秘密 报告.bin"
    assert len(share["code"]) == 6
    assert share["max_downloads"] == 2

    missing = client.post("/api/v1/pickup", json={"code": "ZZZZZZ"})
    assert missing.status_code == 404

    pickup = client.post("/api/v1/pickup", json={"code": share["code"].lower()})
    assert pickup.status_code == 200, pickup.text
    body = pickup.json()
    assert body["share"]["size"] == len(payload)

    download = client.get(f"/api/v1/download/{body['ticket']}")
    assert download.status_code == 200
    assert download.content == payload

    # 第二次下载后达到次数上限，再次取件应提示次数用尽
    second = client.post("/api/v1/pickup", json={"code": share["code"]})
    assert second.status_code == 200
    again = client.get(f"/api/v1/download/{second.json()['ticket']}")
    assert again.status_code == 200
    exhausted = client.post("/api/v1/pickup", json={"code": share["code"]})
    assert exhausted.status_code == 410

    # 密文落盘：磁盘上不应出现明文片段
    data_dir = os.environ["MINISPEED_DATA_DIR"]
    found_plain = False
    for root, _dirs, files in os.walk(os.path.join(data_dir, "blobs")):
        for name in files:
            with open(os.path.join(root, name), "rb") as handle:
                if payload[:4096] in handle.read():
                    found_plain = True
    assert found_plain is False


def test_instant_upload_reuses_blob(client, token):
    payload = make_payload(500 * 1024)
    digest = hashlib.sha256(payload).hexdigest()

    first = client.post(
        "/api/v1/upload/init",
        json={"filename": "origin.bin", "size": len(payload), "sha256": digest, "expire_hours": 1},
    )
    assert first.status_code == 200
    upload_id = first.json()["upload_id"]
    assert client.put(f"/api/v1/upload/{upload_id}/chunk/0", content=payload).status_code == 200
    assert client.post(f"/api/v1/upload/{upload_id}/complete", json={}).status_code == 200

    init = client.post(
        "/api/v1/upload/init",
        json={"filename": "copy.bin", "size": len(payload), "sha256": digest, "expire_hours": 1},
    )
    assert init.status_code == 200
    assert init.json()["instant"] is True
    code = init.json()["share"]["code"]

    pickup = client.post("/api/v1/pickup", json={"code": code})
    assert pickup.status_code == 200
    download = client.get(f"/api/v1/download/{pickup.json()['ticket']}")
    assert download.content == payload

    files = client.get("/api/v1/admin/files", headers=auth(token)).json()
    assert files["total"] >= 1
    target = next(item for item in files["items"] if item["sha256"] == digest)
    assert target["size"] == len(payload)
    assert target["stored_size"] > len(payload)  # 密文包含头部与认证标签


def test_text_share(client):
    created = client.post(
        "/api/v1/upload/text",
        json={"content": "# 你好\n极简快传文本分享", "expire_hours": 1},
    )
    assert created.status_code == 200, created.text
    code = created.json()["share"]["code"]
    pickup = client.post("/api/v1/pickup", json={"code": code})
    assert pickup.status_code == 200
    assert "极简快传" in pickup.json()["text"]


def test_manage_token_required(client):
    created = client.post(
        "/api/v1/upload/text", json={"content": "delete me", "expire_hours": 1}
    ).json()["share"]
    assert client.delete(f"/api/v1/share/{created['code']}").status_code == 422
    assert (
        client.delete(
            f"/api/v1/share/{created['code']}", headers={"X-Manage-Token": "bad-token"}
        ).status_code
        == 403
    )
    ok = client.delete(
        f"/api/v1/share/{created['code']}", headers={"X-Manage-Token": created["manage_token"]}
    )
    assert ok.status_code == 200


def test_admin_endpoints(client, token):
    headers = auth(token)

    # 保证本用例独立可运行
    seed = client.post("/api/v1/upload/text", json={"content": "审计测试文本", "expire_hours": 1})
    assert seed.status_code == 200

    dashboard = client.get("/api/v1/admin/dashboard", headers=headers)
    assert dashboard.status_code == 200
    assert dashboard.json()["totals"]["transfers"] >= 1

    shares = client.get("/api/v1/admin/shares?page=1&size=10", headers=headers).json()
    assert shares["total"] >= 1
    assert len(shares["items"][0]["code"]) == 6

    filtered = client.get("/api/v1/admin/shares?status=active", headers=headers)
    assert filtered.status_code == 200

    files = client.get("/api/v1/admin/files", headers=headers).json()
    assert "items" in files
    if files["items"]:
        blob_id = files["items"][0]["id"]
        conflict = client.request(
            "DELETE", f"/api/v1/admin/files/{blob_id}", json={"force": False}, headers=headers
        )
        assert conflict.status_code in (200, 409)

    storage = client.get("/api/v1/admin/storage", headers=headers)
    assert storage.status_code == 200
    assert storage.json()["usage"]["blob_count"] >= 1

    for path in [
        "/api/v1/admin/stats/overview?days=14",
        "/api/v1/admin/stats/types",
        "/api/v1/admin/stats/top",
        "/api/v1/admin/audit",
        "/api/v1/admin/settings",
        "/api/v1/admin/system",
        "/api/v1/admin/cleanup/logs",
    ]:
        response = client.get(path, headers=headers)
        assert response.status_code == 200, (path, response.text)

    updated = client.put(
        "/api/v1/admin/settings",
        json={"site_name": "极简快传测试", "max_file_size_mb": 16},
        headers=headers,
    )
    assert updated.status_code == 200
    assert updated.json()["site_name"] == "极简快传测试"
    assert client.get("/api/v1/site").json()["settings"]["max_file_size_mb"] == 16

    cleanup = client.post("/api/v1/admin/cleanup/run", headers=headers)
    assert cleanup.status_code == 200

    system = client.get("/api/v1/admin/system", headers=headers).json()
    assert system["app"]["version"]
    assert system["database"]["shares"] >= 1


def test_admin_requires_auth(client):
    assert client.get("/api/v1/admin/dashboard").status_code == 401
    assert client.get("/api/v1/admin/shares").status_code == 401


def test_cleanup_destroys_expired_text(client):
    created = client.post(
        "/api/v1/upload/text",
        json={"content": "到期后不应留在数据库里的正文", "expire_hours": 1},
    )
    assert created.status_code == 200
    code = created.json()["share"]["code"]

    db = SessionLocal()
    try:
        share = share_service.find_by_code(db, code)
        assert share is not None and share.text_enc
        share.expire_at = utcnow() - timedelta(minutes=1)
        db.commit()

        result = cleanup.run_cleanup(db, trigger="test")
        assert result["expired_shares"] >= 1
        db.refresh(share)
        assert share.status == "expired"
        assert share.text_enc is None
    finally:
        db.close()
