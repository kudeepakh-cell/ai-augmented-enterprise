"""
Chapter 5 — Streaming AI responses via Server-Sent Events (SSE).
Streams tokens as they arrive so the UI updates in real time.
"""
import asyncio
import json
import os

import httpx
from fastapi import FastAPI
from fastapi.responses import StreamingResponse

app = FastAPI()


async def stream_ai_response(prompt: str, user_message: str):
    """Yield SSE-formatted chunks from an OpenAI streaming completion."""
    payload = {
        "model": "gpt-4o",
        "stream": True,
        "messages": [
            {"role": "system", "content": prompt},
            {"role": "user", "content": user_message},
        ],
    }

    headers = {
        "Authorization": f"Bearer {os.environ['OPENAI_API_KEY']}",
        "Content-Type": "application/json",
    }

    async with httpx.AsyncClient(timeout=60) as client:
        async with client.stream(
            "POST",
            "https://api.openai.com/v1/chat/completions",
            headers=headers,
            json=payload,
        ) as response:
            async for line in response.aiter_lines():
                if line.startswith("data: "):
                    data = line[6:]
                    if data == "[DONE]":
                        yield "data: [DONE]\n\n"
                        break
                    try:
                        chunk = json.loads(data)
                        delta = chunk["choices"][0]["delta"].get("content", "")
                        if delta:
                            yield f"data: {json.dumps({'text': delta})}\n\n"
                    except json.JSONDecodeError:
                        continue


@app.post("/api/v1/stream/describe")
async def stream_describe(body: dict):
    """Stream product description tokens as SSE."""
    system = (
        "You are a product copywriter. Write a compelling product description "
        "with bullet points. Be accurate and concise."
    )
    return StreamingResponse(
        stream_ai_response(system, json.dumps(body)),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
