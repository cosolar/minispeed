"""登录地解析：ip2region 离线库格式化与查询。"""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.main import app
from app.services.geo import DEFAULT_DB, _format_region, lookup_location


def test_format_region():
    # v4 库：国家|省份|城市|运营商|国家代码
    assert _format_region("中国|江苏省|南京市|南京新锋信息|CN") == "江苏省 南京市 · 南京新锋信息"
    assert (
        _format_region("United States|California|Mountain View|Google LLC|US")
        == "United States Mountain View"
    )
    # v1 库：国家|区域|省份|城市|运营商
    assert _format_region("中国|0|湖南省|长沙市|电信") == "湖南省 长沙市 · 电信"
    assert _format_region("中国|0|北京|北京市|联通") == "北京市 · 联通"
    assert _format_region("中国|0|广东省|深圳市|0") == "广东省 深圳市"
    assert _format_region("中国|0|0|0|0") == ""
    assert _format_region("") == ""


def test_lookup_private_and_invalid():
    assert lookup_location("127.0.0.1") == "内网"
    assert lookup_location("192.168.1.8") == "内网"
    assert lookup_location("10.1.2.3") == "内网"
    assert lookup_location("::1") == "内网"
    assert lookup_location("not-an-ip") == ""
    assert lookup_location("") == ""


def test_lookup_public_ip():
    assert DEFAULT_DB.is_file(), "应随项目携带 ip2region 离线库"
    location = lookup_location("114.114.114.114")
    assert location and "·" in location


def test_logins_api_returns_location():
    with TestClient(app) as client:
        login = client.post(
            "/api/v1/auth/login", json={"email": "admin", "password": "TestPass123!"}
        )
        assert login.status_code == 200, login.text
        response = client.get(
            "/api/v1/user/logins",
            headers={"Authorization": f"Bearer {login.json()['access_token']}"},
        )
        assert response.status_code == 200, response.text
        items = response.json()["items"]
        assert items and "location" in items[0]
