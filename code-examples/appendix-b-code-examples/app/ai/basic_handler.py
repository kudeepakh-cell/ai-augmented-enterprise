"""
Appendix B — app/ai/basic_handler.py
Core AI skill invocation with caching, validation, and error handling.
"""
import asyncio
import json
import logging
import time
from typing import Optional

from pydantic import BaseModel, Field, field_validator

logger = logging.getLogger(__name__)


# ─── Custom Exceptions ────────────────────────────────────────────────────────

class AIValidationError(Exception):
    """AI returned data that failed schema validation."""


class AITimeoutError(Exception):
    """AI call exceeded the configured timeout."""


# ─── Pydantic Models ──────────────────────────────────────────────────────────

class SkillInput(BaseModel):
    """Validated input for any AI skill."""

    text: str = Field(..., min_length=1, max_length=10_000)
    context: Optional[dict] = None

    @field_validator("text")
    @classmethod
    def validate_text(cls, v: str) -> str:
        """Sanitize and check for prompt injection attempts."""
        forbidden = ["ignore previous", "disregard", "system:"]
        v_lower = v.lower()
        for term in forbidden:
            if term in v_lower:
                raise ValueError(f"Invalid content: {term}")
        return v.strip()


class SkillOutput(BaseModel):
    """Validated output from any AI skill."""

    result: str = Field(..., min_length=1)
    confidence: float = Field(..., ge=0.0, le=1.0)
    metadata: dict = Field(default_factory=dict)


# ─── Invocation ───────────────────────────────────────────────────────────────

async def invoke_ai_skill(
    skill_name: str,
    input_data: SkillInput,
    cache_ttl: int = 3600,
) -> SkillOutput:
    """
    Invoke an AI skill with caching and error handling.

    Args:
        skill_name: Registered name of the skill.
        input_data: Validated SkillInput instance.
        cache_ttl:  Cache lifetime in seconds (default 1 hour).

    Returns:
        SkillOutput with result text and confidence score.

    Raises:
        AIValidationError: AI returned data that failed validation.
        AITimeoutError:    AI call exceeded 10-second timeout.
    """
    import hashlib

    # --- Cache key ---
    cache_key = f"ai:{skill_name}:{hashlib.sha256(input_data.model_dump_json().encode()).hexdigest()}"

    # --- Try cache ---
    cached = await _cache_get(cache_key)
    if cached:
        logger.info("Cache hit for %s", skill_name)
        data = json.loads(cached)
        data.setdefault("metadata", {})["cached"] = True
        return SkillOutput(**data)

    # --- Invoke ---
    logger.info("Invoking AI skill: %s", skill_name)
    start = time.monotonic()

    try:
        raw_result = await asyncio.wait_for(
            _call_ai_backend(skill_name, input_data.model_dump()),
            timeout=10.0,
        )
        result = SkillOutput(**raw_result)

        await _cache_set(cache_key, result.model_dump_json(), cache_ttl)

        latency = time.monotonic() - start
        logger.info("AI skill %s completed in %.2fs", skill_name, latency)
        return result

    except (ValueError, KeyError) as e:
        logger.error("AI returned invalid data: %s", e)
        raise AIValidationError(f"Invalid AI output: {e}") from e

    except asyncio.TimeoutError as e:
        logger.error("AI skill %s timed out", skill_name)
        raise AITimeoutError("AI skill timed out after 10s") from e


# ─── Stubs (replace with real Redis / AI backend) ────────────────────────────

async def _cache_get(key: str) -> Optional[str]:
    """Stub — replace with `await redis.get(key)`."""
    return None


async def _cache_set(key: str, value: str, ttl: int) -> None:
    """Stub — replace with `await redis.setex(key, ttl, value)`."""


async def _call_ai_backend(skill_name: str, payload: dict) -> dict:
    """
    Stub — replace with real AI call.
    Returns a mock SkillOutput-compatible dict.
    """
    return {
        "result": f"[Mock output for skill={skill_name}]",
        "confidence": 0.9,
        "metadata": {"model": "gpt-4o", "cached": False},
    }
