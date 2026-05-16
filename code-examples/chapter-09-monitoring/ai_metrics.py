"""
Chapter 9 — Monitoring & observability for AI skill calls.
Records latency, token usage, cost, and error rates with Prometheus metrics.
"""
import asyncio
import time
from functools import wraps
from typing import Any, Callable

try:
    from prometheus_client import Counter, Histogram, Gauge, start_http_server

    AI_REQUEST_TOTAL = Counter(
        "ai_requests_total", "Total AI skill invocations", ["skill", "status"]
    )
    AI_LATENCY_SECONDS = Histogram(
        "ai_latency_seconds", "AI skill latency", ["skill"],
        buckets=[0.5, 1.0, 2.0, 5.0, 10.0, 30.0],
    )
    AI_TOKEN_USAGE = Counter(
        "ai_tokens_total", "Total tokens used", ["skill", "direction"]
    )
    AI_COST_USD = Counter("ai_cost_usd_total", "Estimated cost in USD", ["skill"])
    PROMETHEUS_AVAILABLE = True
except ImportError:
    PROMETHEUS_AVAILABLE = False
    print("prometheus_client not installed — metrics disabled")


# ─── Cost estimates (USD per 1k tokens) ──────────────────────────────────────
COST_PER_1K = {
    "gpt-4o": {"input": 0.005, "output": 0.015},
    "gpt-4o-mini": {"input": 0.00015, "output": 0.0006},
    "gpt-3.5-turbo": {"input": 0.0005, "output": 0.0015},
}


def estimate_cost(model: str, prompt_tokens: int, completion_tokens: int) -> float:
    """Return estimated USD cost for this AI call."""
    rates = COST_PER_1K.get(model, COST_PER_1K["gpt-4o"])
    return (prompt_tokens / 1000 * rates["input"]) + (
        completion_tokens / 1000 * rates["output"]
    )


def observe_ai_call(skill_name: str):
    """
    Decorator that automatically records metrics for any async AI skill function.

    Usage:
        @observe_ai_call("product_description")
        async def describe_product(input_data): ...
    """
    def decorator(fn: Callable) -> Callable:
        @wraps(fn)
        async def wrapper(*args, **kwargs):
            start = time.perf_counter()
            status = "success"
            try:
                result = await fn(*args, **kwargs)
                return result
            except Exception as e:
                status = "error"
                raise
            finally:
                elapsed = time.perf_counter() - start
                if PROMETHEUS_AVAILABLE:
                    AI_REQUEST_TOTAL.labels(skill=skill_name, status=status).inc()
                    AI_LATENCY_SECONDS.labels(skill=skill_name).observe(elapsed)
                print(f"[metrics] skill={skill_name} status={status} latency={elapsed:.2f}s")
        return wrapper
    return decorator


# ─── Structured log helper ────────────────────────────────────────────────────
import json
import logging

logger = logging.getLogger("ai_monitor")


def log_ai_call(
    skill: str,
    model: str,
    prompt_tokens: int,
    completion_tokens: int,
    latency_s: float,
    success: bool,
):
    """Emit a structured JSON log line for each AI call."""
    cost = estimate_cost(model, prompt_tokens, completion_tokens)
    logger.info(
        json.dumps({
            "event": "ai_call",
            "skill": skill,
            "model": model,
            "prompt_tokens": prompt_tokens,
            "completion_tokens": completion_tokens,
            "total_tokens": prompt_tokens + completion_tokens,
            "cost_usd": round(cost, 6),
            "latency_s": round(latency_s, 3),
            "success": success,
        })
    )
