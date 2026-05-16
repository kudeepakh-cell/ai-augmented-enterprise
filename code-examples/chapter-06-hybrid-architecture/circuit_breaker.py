"""
Chapter 6 — Circuit breaker for AI service calls.
Prevents cascade failures when the AI backend is degraded.
"""
import asyncio
import time
from enum import Enum
from typing import Any, Callable


class State(Enum):
    CLOSED = "closed"      # Normal — calls pass through
    OPEN = "open"          # Failing — calls rejected immediately
    HALF_OPEN = "half_open"  # Testing — one probe call allowed


class CircuitBreaker:
    """
    Circuit breaker for async AI API calls.

    States:
        CLOSED   → calls flow through; failures increment counter
        OPEN     → calls fail fast; resets after `reset_timeout` seconds
        HALF_OPEN → one call allowed; success closes, failure reopens
    """

    def __init__(
        self,
        failure_threshold: int = 5,
        reset_timeout: float = 60.0,
        half_open_max: int = 1,
    ):
        self.failure_threshold = failure_threshold
        self.reset_timeout = reset_timeout
        self.half_open_max = half_open_max

        self._state = State.CLOSED
        self._failure_count = 0
        self._last_failure_time: float | None = None
        self._lock = asyncio.Lock()

    @property
    def state(self) -> State:
        return self._state

    async def call(self, fn: Callable, *args, **kwargs) -> Any:
        """Execute `fn(*args, **kwargs)` through the circuit breaker."""
        async with self._lock:
            if self._state == State.OPEN:
                elapsed = time.monotonic() - (self._last_failure_time or 0)
                if elapsed >= self.reset_timeout:
                    self._state = State.HALF_OPEN
                else:
                    raise CircuitOpenError(
                        f"Circuit is OPEN. Retry in {self.reset_timeout - elapsed:.0f}s"
                    )

        try:
            result = await fn(*args, **kwargs)
            await self._on_success()
            return result
        except Exception as e:
            await self._on_failure()
            raise

    async def _on_success(self):
        async with self._lock:
            self._failure_count = 0
            self._state = State.CLOSED

    async def _on_failure(self):
        async with self._lock:
            self._failure_count += 1
            self._last_failure_time = time.monotonic()
            if self._failure_count >= self.failure_threshold:
                self._state = State.OPEN


class CircuitOpenError(Exception):
    """Raised when a call is rejected because the circuit is OPEN."""
