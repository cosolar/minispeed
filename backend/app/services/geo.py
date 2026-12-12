"""登录地解析：基于 ip2region 离线库（可选），库缺失时静默降级为仅显示 IP。"""

from __future__ import annotations

import ipaddress
import logging
import os
import threading
from functools import lru_cache
from pathlib import Path

from app.vendor.ip2region import IPv4, Searcher, new_with_buffer

logger = logging.getLogger("minispeed.geo")

DEFAULT_DB = Path(__file__).resolve().parents[1] / "assets" / "ip2region_v4.xdb"

_searcher: Searcher | None = None
_loaded = False
_lock = threading.Lock()


def _db_path() -> Path:
    raw = os.getenv("MINISPEED_GEOIP_DB", "").strip()
    return Path(raw).expanduser() if raw else DEFAULT_DB


def _get_searcher() -> Searcher | None:
    global _searcher, _loaded
    if _loaded:
        return _searcher

    with _lock:
        if _loaded:
            return _searcher
        _loaded = True
        path = _db_path()
        if not path.is_file():
            logger.info("未找到 IP 归属地库 %s，登录地仅显示 IP", path)
            return None
        try:
            _searcher = new_with_buffer(IPv4, path.read_bytes())
            logger.info("已加载 IP 归属地库 %s", path)
        except Exception:  # 损坏的库不应该影响启动
            logger.warning("IP 归属地库加载失败，登录地仅显示 IP", exc_info=True)
            _searcher = None
        return _searcher


def _pick(parts: list[str], index: int) -> str:
    if len(parts) <= index:
        return ""
    value = parts[index].strip()
    return "" if value in {"", "0"} else value


def _fields(raw: str) -> tuple[str, str, str, str]:
    """拆出（国家, 省份, 城市, 运营商），兼容两种 xdb 字段布局。

    v4 库：`中国|江苏省|南京市|南京新锋信息|CN`
    v1 库：`中国|0|湖南省|长沙市|电信`
    """
    parts = raw.split("|")
    code = _pick(parts, 4)
    is_v4 = len(code) == 2 and code.isascii() and code.isalpha() and code.isupper()
    if is_v4:
        return _pick(parts, 0), _pick(parts, 1), _pick(parts, 2), _pick(parts, 3)
    return _pick(parts, 0), _pick(parts, 2), _pick(parts, 3), _pick(parts, 4)


def _format_region(raw: str) -> str:
    """把 `中国|江苏省|南京市|南京新锋信息|CN` 整理成 `江苏省 南京市 · 南京新锋信息`。"""
    if not raw:
        return ""
    country, province, city, isp = _fields(raw)
    if not country:
        return ""

    if country != "中国":
        return " ".join(value for value in (country, city or province) if value)

    place = province
    if city:
        # 直辖市常写作「北京|北京市」，省市互相包含时只保留更完整的那个
        if city == province or city.startswith(province) or province.startswith(city):
            place = city if len(city) >= len(province) else province
        elif province:
            place = f"{province} {city}"
        else:
            place = city
    if isp:
        return f"{place} · {isp}" if place else isp
    return place


@lru_cache(maxsize=4096)
def lookup_location(ip: str) -> str:
    """返回 IP 对应的归属地描述；无法解析时返回空字符串。"""
    ip = (ip or "").strip()
    if not ip:
        return ""
    try:
        addr = ipaddress.ip_address(ip)
    except ValueError:
        return ""

    if addr.is_private or addr.is_loopback or addr.is_link_local:
        return "内网"
    if addr.version != 4:
        return ""

    searcher = _get_searcher()
    if searcher is None:
        return ""
    try:
        return _format_region(searcher.search(ip))
    except Exception:
        return ""
