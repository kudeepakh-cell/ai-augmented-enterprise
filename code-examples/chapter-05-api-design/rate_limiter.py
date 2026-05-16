"""
Chapter 5 — Token bucket rate limiter for AI API calls.
Prevents runaway costs and respects upstream provider limits.
"""
import asyncio
import time
from collections import defaultdict
from typing import Optional


class TokenBucket:
    """Thread-safe async token bucket rate limiter."""

    def __init__(self, rate: float, capacity: float):
        """
        Args:
            rate:     Tokens added per second.
            capacity: Maximum bucket size (burst capacity).
        """
        self.rate = rate
        self.capacity = capacity
        self._tokens = capacity
        self._last_refill = time.monotonic()
        self._lock = asyncio.Lock()

    async def acquire(self, tokens: float = 1.0) -> bool:
        """
        Try to acquire `tokens` from the bucket.

        Returns True if acquired immediately, False if rate limit exceeded.
        """
        async with self._lock:
            self._refill()
            if self._tokens >= tokens:
                self._tokens -= tokens
                return True
            return False

    async def wait_and_acquire(self, tokens: float = 1.0, timeout: float = 30.0) -> bool:
        """Block until tokens are available or timeout expires."""
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            if await self.acquire(tokens):
                return True
            await asyncio.sleep(0.05)
        return False

    def _refill(self):
        now = time.monotonic()
        elapsed = now - self._last_refill
        self._tokens = min(self.capacity, self._tokens + elapsed * self.rate)
        self._last_refill = now


class PerUserRateLimiter:
    """Rate limiter that tracks limits per user ID."""

    def __init__(self, rate: float = 1.0, capacity: float = 10.0):
        self._buckets: dict[str, TokenBucket] = defaultdict(
            lambda: TokenBucket(rate, capacity)
        )

    async def check(self, user_id: str) -> bool:
        return await self._buckets[user_id].acquire()


# ─── FastAPI integration ──────────────────────────────────────────────────────
from fastapi import HTTPException, Request

_limiter = PerUserRateLimiter(rate=1.0, capacity=5.0)  # 1 req/s, burst 5


async def rate_limit_dependency(request: Request):
    user_id = request.headers.get("X-User-ID", "anonymous")
    allowed = await _limiter.check(user_id)
    if not allowed:
        raise HTTPException(status_code=429, detail="Rate limit exceeded")
