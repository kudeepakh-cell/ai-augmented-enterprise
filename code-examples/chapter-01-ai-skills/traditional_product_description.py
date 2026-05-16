"""
Chapter 1 — Traditional (deterministic) product description generator.
Demonstrates the rigid template-based approach before AI augmentation.
"""
from dataclasses import dataclass, field
from typing import List

BENEFIT_MAP = {
    "electronics": "delivers cutting-edge performance",
    "clothing": "combines style with comfort",
    "books": "expands your knowledge and perspective",
    "home": "enhances your living space",
}


@dataclass
class Product:
    name: str
    category: str
    price: float
    features: List[str] = field(default_factory=list)


def generate_product_description(product: Product) -> str:
    """Generate a product description using templates — deterministic."""

    template = (
        "{name} - {category}\n\n"
        "{name} is a high-quality {category} that {benefits}.\n\n"
        "Features:\n{features}\n\n"
        "Price: ${price:.2f}"
    )

    benefits = BENEFIT_MAP.get(product.category, "delivers excellent value")
    features_str = "\n".join(f"• {f}" for f in product.features)

    return template.format(
        name=product.name,
        category=product.category,
        benefits=benefits,
        features=features_str,
        price=product.price,
    )


def calculate_discount(product: Product) -> float:
    """Apply business rules — same input always produces same output."""
    if product.category == "electronics" and product.price > 1000:
        return product.price * 0.9  # 10% off
    return product.price


if __name__ == "__main__":
    laptop = Product(
        name="ProBook X1",
        category="electronics",
        price=1299.99,
        features=["16GB RAM", "512GB SSD", "14-inch 4K display", "12-hour battery"],
    )
    print(generate_product_description(laptop))
    print(f"\nDiscounted price: ${calculate_discount(laptop):.2f}")
