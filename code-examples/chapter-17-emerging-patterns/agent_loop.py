"""
Chapter 17 — Basic autonomous agent loop with tool use.
The agent reasons, picks tools, acts, and observes until the task is done.
"""
import asyncio
import json
import os
from typing import Any

import httpx

# ─── Tool Registry ────────────────────────────────────────────────────────────

TOOLS: list[dict] = []
_TOOL_IMPL: dict[str, Any] = {}


def register_tool(name: str, description: str, parameters: dict):
    """Decorator: register a function as an agent-callable tool."""
    def decorator(fn):
        TOOLS.append({
            "type": "function",
            "function": {"name": name, "description": description, "parameters": parameters},
        })
        _TOOL_IMPL[name] = fn
        return fn
    return decorator


# ─── Example Tools ────────────────────────────────────────────────────────────

@register_tool(
    name="search_products",
    description="Search the product catalog by keyword.",
    parameters={
        "type": "object",
        "properties": {
            "query": {"type": "string"},
            "limit": {"type": "integer", "default": 5},
        },
        "required": ["query"],
    },
)
async def search_products(query: str, limit: int = 5) -> list[dict]:
    """Stub — replace with real vector search."""
    return [{"id": "p1", "name": f"Product matching '{query}'", "price": 99.99}]


@register_tool(
    name="get_product",
    description="Get full details for a specific product by ID.",
    parameters={
        "type": "object",
        "properties": {"product_id": {"type": "string"}},
        "required": ["product_id"],
    },
)
async def get_product(product_id: str) -> dict:
    """Stub — replace with real DB lookup."""
    return {"id": product_id, "name": "ProBook X1", "price": 1299.99, "in_stock": True}


# ─── Agent Loop ───────────────────────────────────────────────────────────────

async def run_agent(goal: str, max_steps: int = 10) -> str:
    """
    Autonomous agent loop.
    Continues until the model signals task completion (finish_reason = 'stop').
    """
    messages = [
        {
            "role": "system",
            "content": (
                "You are a product research agent. Use the available tools to gather "
                "information and answer the user's question accurately. "
                "When you have enough information, provide a final answer."
            ),
        },
        {"role": "user", "content": goal},
    ]

    api_key = os.environ["OPENAI_API_KEY"]
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}

    async with httpx.AsyncClient(timeout=60) as client:
        for step in range(max_steps):
            payload = {"model": "gpt-4o", "tools": TOOLS, "messages": messages}
            resp = await client.post(
                "https://api.openai.com/v1/chat/completions",
                headers=headers,
                json=payload,
            )
            resp.raise_for_status()
            choice = resp.json()["choices"][0]
            message = choice["message"]
            messages.append(message)

            print(f"[Step {step + 1}] finish_reason={choice['finish_reason']}")

            if choice["finish_reason"] == "stop":
                return message.get("content", "")

            # Execute tool calls
            for tc in message.get("tool_calls", []):
                fn_name = tc["function"]["name"]
                fn_args = json.loads(tc["function"]["arguments"])
                fn = _TOOL_IMPL.get(fn_name)
                tool_result = (await fn(**fn_args)) if fn else {"error": f"Unknown tool: {fn_name}"}
                messages.append({
                    "role": "tool",
                    "tool_call_id": tc["id"],
                    "content": json.dumps(tool_result),
                })

    return "Max steps reached without a final answer."


if __name__ == "__main__":
    answer = asyncio.run(run_agent(
        "Find wireless headphones under $200 and tell me which one has the best value."
    ))
    print("\n=== Final Answer ===")
    print(answer)
