"""
Chapter 5 — FastAPI endpoint wrapping an AI skill.
Shows how to expose an AI skill as a REST API with proper validation.
"""
from fastapi import FastAPI, HTTPException, Depends
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
import asyncio
import json
import os

app = FastAPI(title="AI Skills API", version="1.0.0")


# ─── Request / Response Models ────────────────────────────────────────────────

class ProductDescriptionRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=200)
    category: str = Field(..., min_length=1, max_length=100)
    price: float = Field(..., gt=0)
    features: list[str] = Field(default_factory=list, max_length=20)

class ProductDescriptionResponse(BaseModel):
    description: str
    model: str
    cached: bool = False


# ─── AI Client (injected) ─────────────────────────────────────────────────────

async def get_ai_client():
    """Dependency — returns a shared async HTTP client."""
    import httpx
    async with httpx.AsyncClient(timeout=30) as client:
        yield client


# ─── Endpoints ────────────────────────────────────────────────────────────────

@app.post("/api/v1/products/describe", response_model=ProductDescriptionResponse)
async def describe_product(
    request: ProductDescriptionRequest,
    client=Depends(get_ai_client),
):
    """Generate an AI product description."""
    system_prompt = (
        "You are a product copywriter. Write a compelling 2-3 sentence description "
        "followed by 3-5 bullet points highlighting key features. Be accurate — "
        "never invent specifications."
    )

    payload = {
        "model": "gpt-4o",
        "temperature": 0.3,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": json.dumps(request.model_dump())},
        ],
    }

    response = await client.post(
        "https://api.openai.com/v1/chat/completions",
        headers={"Authorization": f"Bearer {os.environ['OPENAI_API_KEY']}"},
        json=payload,
    )

    if response.status_code != 200:
        raise HTTPException(status_code=502, detail="AI service unavailable")

    text = response.json()["choices"][0]["message"]["content"].strip()
    return ProductDescriptionResponse(description=text, model="gpt-4o")


@app.get("/api/v1/health")
async def health():
    return {"status": "ok"}
