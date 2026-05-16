"""
Chapter 14 — Shadow mode: run AI alongside legacy system without user impact.
Compares outputs and logs divergences for offline analysis.
"""
import asyncio
import json
import logging
from dataclasses import asdict, dataclass, field
from datetime import datetime
from typing import Any, Callable

logger = logging.getLogger(__name__)


@dataclass
class ShadowResult:
    request_id: str
    input_hash: str
    legacy_output: Any
    ai_output: Any
    diverged: bool
    divergence_reason: str = ""
    legacy_latency_ms: float = 0.0
    ai_latency_ms: float = 0.0
    timestamp: str = field(default_factory=lambda: datetime.utcnow().isoformat())


async def shadow_call(
    request_id: str,
    input_data: dict,
    legacy_fn: Callable,
    ai_fn: Callable,
    compare_fn: Callable[[Any, Any], tuple[bool, str]] | None = None,
) -> Any:
    """
    Call both legacy and AI functions in parallel.
    Returns the LEGACY result (user is unaffected).
    Logs any divergence for analysis.

    Args:
        request_id:  Unique request identifier for correlation.
        input_data:  The input passed to both functions.
        legacy_fn:   The existing deterministic function.
        ai_fn:       The new AI-powered function.
        compare_fn:  Optional custom comparator. Returns (diverged, reason).
    """
    import hashlib
    import time

    input_hash = hashlib.sha256(json.dumps(input_data, sort_keys=True).encode()).hexdigest()[:16]

    legacy_start = time.monotonic()
    ai_start = time.monotonic()

    # Run both in parallel — failures in AI path are suppressed
    legacy_task = asyncio.create_task(_run_safe(legacy_fn, input_data))
    ai_task = asyncio.create_task(_run_safe(ai_fn, input_data))

    legacy_output, legacy_err = await legacy_task
    ai_output, ai_err = await ai_task

    legacy_ms = (time.monotonic() - legacy_start) * 1000
    ai_ms = (time.monotonic() - ai_start) * 1000

    # Compare
    if ai_err:
        diverged, reason = True, f"AI error: {ai_err}"
    elif compare_fn:
        diverged, reason = compare_fn(legacy_output, ai_output)
    else:
        diverged = legacy_output != ai_output
        reason = "outputs differ" if diverged else ""

    result = ShadowResult(
        request_id=request_id,
        input_hash=input_hash,
        legacy_output=legacy_output,
        ai_output=ai_output,
        diverged=diverged,
        divergence_reason=reason,
        legacy_latency_ms=round(legacy_ms, 1),
        ai_latency_ms=round(ai_ms, 1),
    )

    if diverged:
        logger.warning("SHADOW DIVERGENCE %s: %s", request_id, asdict(result))
    else:
        logger.debug("Shadow match %s", request_id)

    # Always return legacy output — users are unaffected
    if legacy_err:
        raise legacy_err
    return legacy_output


async def _run_safe(fn: Callable, *args) -> tuple[Any, Exception | None]:
    try:
        return await fn(*args), None
    except Exception as e:
        return None, e
