"""
Chapter 7 — OpenAI function/tool calling example.
Lets the model request real data (weather, database) via defined tools.
"""
import json
import os
from typing import Any

import httpx


# ─── Tool Definitions (sent to the model) ────────────────────────────────────

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "get_product_details",
            "description": "Retrieve product details from the catalog database.",
            "parameters": {
                "type": "object",
                "properties": {
                    "product_id": {"type": "string", "description": "The product UUID."},
                },
                "required": ["product_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "check_inventory",
            "description": "Check current inventory level for a product.",
            "parameters": {
                "type": "object",
                "properties": {
                    "product_id": {"type": "string"},
                    "warehouse": {"type": "string", "description": "Warehouse code (optional)."},
                },
                "required": ["product_id"],
            },
        },
    },
]


# ─── Tool Implementations ─────────────────────────────────────────────────────

async def get_product_details(product_id: str) -> dict:
    """Stub — replace with real DB lookup."""
    return {
        "id": product_id,
        "name": "ProBook X1",
        "category": "electronics",
        "price": 1299.99,
        "attributes": {"ram": "16GB", "storage": "512GB SSD"},
    }


async def check_inventory(product_id: str, warehouse: str = "default") -> dict:
    """Stub — replace with real inventory service call."""
    return {"product_id": product_id, "warehouse": warehouse, "quantity": 42}


TOOL_MAP = {
    "get_product_details": get_product_details,
    "check_inventory": check_inventory,
}


# ─── Agentic Loop ─────────────────────────────────────────────────────────────

async def run_tool_calling_agent(user_message: str) -> str:
    """
    Run an agent loop that uses tool calling to answer questions.

    The model may request tool calls; we execute them and feed results back
    until the model produces a final text response.
    """
    messages = [
        {"role": "system", "content": "You are a helpful product assistant. Use tools to look up accurate data."},
        {"role": "user", "content": user_message},
    ]

    api_key = os.environ["OPENAI_API_KEY"]
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}

    async with httpx.AsyncClient(timeout=60) as client:
        for _ in range(5):  # Max 5 tool-call rounds
            payload = {"model": "gpt-4o", "tools": TOOLS, "messages": messages}
            resp = await client.post(
                "https://api.openai.com/v1/chat/completions",
                headers=headers,
                json=payload,
            )
            resp.raise_for_status()
            data = resp.json()
            choice = data["choices"][0]
            message = choice["message"]
            messages.append(message)

            if choice["finish_reason"] != "tool_calls":
                return message.get("content", "")

            # Execute each requested tool
            for tool_call in message.get("tool_calls", []):
                fn_name = tool_call["function"]["name"]
                fn_args = json.loads(tool_call["function"]["arguments"])
                fn = TOOL_MAP.get(fn_name)
                if fn:
                    result = await fn(**fn_args)
                else:
                    result = {"error": f"Unknown tool: {fn_name}"}

                messages.append({
                    "role": "tool",
                    "tool_call_id": tool_call["id"],
                    "content": json.dumps(result),
                })

    return "Max tool-call rounds reached."


if __name__ == "__main__":
    import asyncio

    answer = asyncio.run(run_tool_calling_agent(
        "What is the current inventory for product ID abc-123?"
    ))
    print(answer)
