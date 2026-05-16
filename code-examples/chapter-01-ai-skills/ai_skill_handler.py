"""
Chapter 1 — AI skill handler with caching and retry logic.
Wraps OpenAI / Anthropic calls in a production-ready invocation pattern.
"""
import hashlib
import json
import os
from pathlib import Path
from typing import Any

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential

# Simple file-based cache for demos (replace with Redis in production)
CACHE_DIR = Path(".cache")
CACHE_DIR.mkdir(exist_ok=True)


def _cache_key(prompt: str, input_data: dict) -> str:
    raw = json.dumps({"prompt": prompt, "input": input_data}, sort_keys=True)
    return hashlib.sha256(raw.encode()).hexdigest()


def _read_cache(key: str) -> str | None:
    path = CACHE_DIR / f"{key}.txt"
    if path.exists():
        return path.read_text(encoding="utf-8")
    return None


def _write_cache(key: str, value: str) -> None:
    path = CACHE_DIR / f"{key}.txt"
    path.write_text(value, encoding="utf-8")


@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
async def invoke_ai_skill(
    system_prompt: str,
    user_input: dict[str, Any],
    model: str = "gpt-4o",
    temperature: float = 0.3,
    use_cache: bool = True,
) -> str:
    """
    Invoke an AI skill with caching and retry.

    Args:
        system_prompt: The skill's role/instructions.
        user_input:    Structured input data for the skill.
        model:         LLM model identifier.
        temperature:   0 = deterministic, 1 = creative.
        use_cache:     Return cached result if available.

    Returns:
        The AI-generated text response.
    """
    cache_key = _cache_key(system_prompt, user_input)

    if use_cache:
        cached = _read_cache(cache_key)
        if cached:
            return cached

    api_key = os.environ["OPENAI_API_KEY"]
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}

    payload = {
        "model": model,
        "temperature": temperature,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": json.dumps(user_input, ensure_ascii=False)},
        ],
    }

    async with httpx.AsyncClient(timeout=30) as client:
        response = await client.post(
            "https://api.openai.com/v1/chat/completions",
            headers=headers,
            json=payload,
        )
        response.raise_for_status()
        result = response.json()["choices"][0]["message"]["content"].strip()

    _write_cache(cache_key, result)
    return result


# --- Demo ---
if __name__ == "__main__":
    import asyncio

    PROMPT = Path("ai_skill_product_description.md").read_text(encoding="utf-8")

    product = {
        "name": "ProBook X1",
        "category": "electronics",
        "price": 1299.99,
        "features": ["16GB RAM", "512GB SSD", "14-inch 4K display", "12-hour battery"],
    }

    async def main():
        result = await invoke_ai_skill(PROMPT, product)
        print(result)

    asyncio.run(main())
