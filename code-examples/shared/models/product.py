"""
Shared — models/product.py
Common Pydantic models used across multiple chapters.
"""
from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field


class ProductBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=200)
    category: str = Field(..., min_length=1, max_length=100)
    price: float = Field(..., gt=0)
    attributes: dict = Field(default_factory=dict)


class ProductCreate(ProductBase):
    pass


class Product(ProductBase):
    id: UUID
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class AIGeneratedDescription(BaseModel):
    id: UUID
    product_id: UUID
    description: str
    quality_score: float = Field(..., ge=0.0, le=1.0)
    model: str = "gpt-4o"
    cost_usd: Optional[float] = None
    created_at: datetime

    class Config:
        from_attributes = True
