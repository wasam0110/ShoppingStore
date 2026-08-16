"""Cart and Wishlist Pydantic v2 schemas."""

from __future__ import annotations

from decimal import Decimal

from pydantic import BaseModel, Field


# ===========================
# Cart
# ===========================

class AddToCartRequest(BaseModel):
    product_id: str
    variant_id: str
    quantity: int = Field(default=1, ge=1, le=99)


class UpdateCartItemRequest(BaseModel):
    quantity: int = Field(ge=1, le=99)


class CartItemResponse(BaseModel):
    model_config = {"from_attributes": True}

    id: str
    cart_id: str
    product_id: str
    variant_id: str
    quantity: int
    # Enriched from product/variant joins
    product_name: str = ""
    product_slug: str = ""
    product_image: str | None = None
    sku: str = ""
    size: str = ""
    color: str = ""
    unit_price: Decimal = Decimal("0")
    total_price: Decimal = Decimal("0")
    available_quantity: int = 0


class CartResponse(BaseModel):
    id: str
    items: list[CartItemResponse] = []
    subtotal: Decimal = Decimal("0")
    item_count: int = 0


# ===========================
# Wishlist
# ===========================

class WishlistItemResponse(BaseModel):
    id: str
    product_id: str
    product_name: str = ""
    product_slug: str = ""
    product_image: str | None = None
    price: Decimal = Decimal("0")
    compare_at_price: Decimal | None = None
    available: bool = True
