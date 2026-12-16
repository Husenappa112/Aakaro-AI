"""Simple in-memory rate limiter. Single-process only; replace with Redis before multi-instance deployment."""
import time
from collections import defaultdict, deque

from fastapi import Request

from app.core.errors import AppError

_hits: dict[tuple[str, str], deque] = defaultdict(deque)


def reset_rate_limits() -> None:
    _hits.clear()


def rate_limit(name: str, limit: int, window_seconds: int):
    def dependency(request: Request) -> None:
        ip = request.client.host if request.client else "unknown"
        q = _hits[(name, ip)]
        now = time.monotonic()
        while q and now - q[0] > window_seconds:
            q.popleft()
        if len(q) >= limit:
            raise AppError("rate_limited", "Too many requests. Please try again later.", 429)
        q.append(now)

    return dependency
