"""轻量内存限流：上传频率、提取码爆破防护。

单进程部署足够；如需多副本，可将同样接口换成 Redis 实现。
"""

from __future__ import annotations

import threading
import time
from collections import defaultdict, deque


class SlidingWindowLimiter:
    def __init__(self) -> None:
        self._hits: dict[str, deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def _prune(self, key: str, window: float, now: float) -> deque[float]:
        bucket = self._hits[key]
        while bucket and bucket[0] <= now - window:
            bucket.popleft()
        return bucket

    def allow(self, key: str, limit: int, window_seconds: float) -> bool:
        if limit <= 0:
            return True
        now = time.time()
        with self._lock:
            bucket = self._prune(key, window_seconds, now)
            if len(bucket) >= limit:
                return False
            bucket.append(now)
            return True

    def count(self, key: str, window_seconds: float) -> int:
        now = time.time()
        with self._lock:
            return len(self._prune(key, window_seconds, now))

    def reset(self, key: str) -> None:
        with self._lock:
            self._hits.pop(key, None)

    def retry_after(self, key: str, limit: int, window_seconds: float) -> int:
        now = time.time()
        with self._lock:
            bucket = self._prune(key, window_seconds, now)
            if len(bucket) < limit:
                return 0
            return max(1, int(bucket[0] + window_seconds - now) + 1)


upload_limiter = SlidingWindowLimiter()
pickup_failure_limiter = SlidingWindowLimiter()
login_limiter = SlidingWindowLimiter()


def client_ip(request) -> str:
    from app.core.config import settings

    if settings.trust_proxy:
        forwarded = request.headers.get("x-forwarded-for")
        if forwarded:
            return forwarded.split(",")[0].strip()
        real = request.headers.get("x-real-ip")
        if real:
            return real.strip()
    return request.client.host if request.client else "unknown"
