"""
Appendix B — app/api/products.py
FastAPI router: AI-powered product description generation endpoint.
"""
import logging

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from pydantic import BaseModel, Field

from app.ai.basic_handler import AITimeoutError, AIValidationError, SkillInput, invoke_ai_skill

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/products", tags=["products"])


# ─── Request / Response Models ────────────────────────────────────────────────

class ProductDescriptionCreate(BaseModel):
    tone: str = Field("professional", pattern="^(professional|casual|playful|technical)$")
    length: int = Field(150, ge=50, le=500)
    keywords: list[str] = Field(default_factory=list, max_length=10)


class ProductDescriptionResponse(BaseModel):
    description: str
    word_count: int
    quality_score: float
    cached: bool = False


# ─── Endpoint ─────────────────────────────────────────────────────────────────

@router.post("/{product_id}/generate-description", response_model=ProductDescriptionResponse)
async def generate_product_description(
    product_id: str,
    input_data: ProductDescriptionCreate,
    background_tasks: BackgroundTasks,
    user_id: str = Depends(_get_current_user_id),
) -> ProductDescriptionResponse:
    """
    Generate an AI product description.

    **Rate Limit:** 10 requests/minute per user.

    **Example Request:**
    ```json
    {"tone": "professional", "length": 200, "keywords": ["wireless", "premium"]}
    ```
    """
    # Fetch product
    product = await _db_get_product(product_id)
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    # Rate limit
    if not await _check_rate_limit(user_id, "generate_description", limit=10):
        raise HTTPException(status_code=429, detail="Rate limit exceeded. Try again in 1 minute.")

    # Build AI input
    ai_input = SkillInput(
        text=f"Product: {product['name']}. Category: {product['category']}.",
        context={
            "attributes": product.get("attributes", {}),
            "tone": input_data.tone,
            "target_length": input_data.length,
            "keywords": input_data.keywords,
        },
    )

    try:
        result = await invoke_ai_skill(
            "product_description_generator",
            ai_input,
            cache_ttl=86400,  # 24 hours
        )

        quality = _score_description(result.result, product, input_data)

        background_tasks.add_task(
            _save_description,
            product_id=product_id,
            user_id=user_id,
            description=result.result,
            quality_score=quality,
        )

        return ProductDescriptionResponse(
            description=result.result,
            word_count=len(result.result.split()),
            quality_score=quality,
            cached=result.metadata.get("cached", False),
        )

    except AIValidationError:
        raise HTTPException(status_code=500, detail="AI returned invalid response. Please try again.")

    except AITimeoutError:
        raise HTTPException(status_code=504, detail="AI request timed out. Please try again.")

    except Exception as e:
        logger.exception("Error generating description: %s", e)
        raise HTTPException(status_code=500, detail="Internal server error")


# ─── Helpers ─────────────────────────────────────────────────────────────────

def _score_description(description: str, product: dict, req: ProductDescriptionCreate) -> float:
    """Score description quality in [0.0, 1.0]."""
    score = 1.0
    words = description.split()

    # Length within 20% of target
    if abs(len(words) - req.length) > req.length * 0.2:
        score -= 0.2

    # Keyword coverage ≥50%
    found = sum(1 for kw in req.keywords if kw.lower() in description.lower())
    if req.keywords and found < len(req.keywords) * 0.5:
        score -= 0.3

    # Product name present
    if product["name"].lower() not in description.lower():
        score -= 0.2

    # At least 3 sentences
    if len(description.split(".")) < 3:
        score -= 0.1

    return max(0.0, min(1.0, score))


async def _save_description(product_id: str, user_id: str, description: str, quality_score: float):
    """Background task: persist generated description to DB."""
    logger.info("Saving description for product %s (quality=%.2f)", product_id, quality_score)
    # Replace with real DB call, e.g.:
    # await db.execute(INSERT INTO ai_generated_descriptions ...)


# ─── Stubs ────────────────────────────────────────────────────────────────────

async def _get_current_user_id() -> str:
    """Stub — replace with real auth dependency."""
    return "demo-user"


async def _db_get_product(product_id: str) -> dict | None:
    """Stub — replace with real DB lookup."""
    return {"id": product_id, "name": "Demo Product", "category": "electronics", "attributes": {}}


async def _check_rate_limit(user_id: str, action: str, limit: int) -> bool:
    """Stub — replace with Redis-backed rate limiter."""
    return True
