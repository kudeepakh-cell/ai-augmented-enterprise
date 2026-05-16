"""
Shared — utils/retry.py
Retry utilities with exponential backoff for AI API calls.
"""
import asyncio
import functools
import logging
from typing import Callable, Type

logger = logging.getLogger(__name__)


def async_retry(
    max_attempts: int = 3,
    base_delay: float = 1.0,
    max_delay: float = 30.0,
    exceptions: tuple[Type[Exception], ...] = (Exception,),
):
    """
    Decorator: retry an async function with exponential backoff.

    Args:
        max_attempts: Maximum total attempts (default 3).
        base_delay:   Initial delay in seconds (doubles each retry).
        max_delay:    Maximum delay between retries.
        exceptions:   Which exception types trigger a retry.
    """
    def decorator(fn: Callable) -> Callable:
        @functools.wraps(fn)
        async def wrapper(*args, **kwargs):
            last_error: Exception | None = None
            for attempt in range(1, max_attempts + 1):
                try:
                    return await fn(*args, **kwargs)
                except exceptions as e:
                    last_error = e
                    if attempt == max_attempts:
                        break
                    delay = min(base_delay * (2 ** (attempt - 1)), max_delay)
                    logger.warning(
                        "Attempt %d/%d failed (%s). Retrying in %.1fs...",
                        attempt, max_attempts, type(e).__name__, delay,
                    )
                    await asyncio.sleep(delay)
            raise last_error
        return wrapper
    return decorator
