"""
Product catalog Pydantic v2 schemas.
Covers: categories, collections, products, variants, images.
"""

from __future__ import annotations

from decimal import Decimal

from pydantic import BaseModel, Field, field_validator, model_validator


# ===========================
# Category Schemas
# ===========================

class CategoryCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    slug: str = Field(min_length=1, max_length=120, pattern=r"^[a-z0-9-]+$")
    description: str | None = None
    image_url: str | None = Field(None, max_length=500)
    parent_id: str | None = None
    position: int = 0
    is_active: bool = True
    seo_title: str | None = Field(None, max_length=200)
    seo_description: str | None = Field(None, max_length=500)


class CategoryUpdate(BaseModel):
    name: str | None = Field(None, min_length=1, max_length=100)
    slug: str | None = Field(None, min_length=1, max_length=120, pattern=r"^[a-z0-9-]+$")
    description: str | None = None
    image_url: str | None = None
    parent_id: str | None = None
    position: int | None = None
    is_active: bool | None = None
    seo_title: str | None = None
    seo_description: str | None = None


class CategoryResponse(BaseModel):
    model_config = {"from_attributes": True}

    id: str
    name: str
    slug: str
    description: str | None
    image_url: str | None
    parent_id: str | None
    position: int
    is_active: bool
    seo_title: str | None
    seo_description: str | None
    product_count: int = 0


# ===========================
# Collection Schemas
# ===========================

class CollectionCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    slug: str = Field(min_length=1, max_length=120, pattern=r"^[a-z0-9-]+$")
    description: str | None = None
    image_url: str | None = Field(None, max_length=500)
    is_active: bool = True
    position: int = 0
    seo_title: str | None = Field(None, max_length=200)
    seo_description: str | None = Field(None, max_length=500)


class CollectionUpdate(BaseModel):
    name: str | None = Field(None, min_length=1, max_length=100)
    slug: str | None = Field(None, pattern=r"^[a-z0-9-]+$")
    description: str | None = None
    image_url: str | None = None
    is_active: bool | None = None
    position: int | None = None
    seo_title: str | None = None
    seo_description: str | None = None


class CollectionResponse(BaseModel):
    model_config = {"from_attributes": True}

    id: str
    name: str
    slug: str
    description: str | None
    image_url: str | None
    is_active: bool
    position: int
    seo_title: str | None
    seo_description: str | None
    product_count: int = 0


# ===========================
# Variant Schemas
# ===========================

class VariantCreate(BaseModel):
    sku: str = Field(min_length=1, max_length=100)
    size: str = Field(min_length=1, max_length=20)
    color: str = Field(min_length=1, max_length=50)
    color_hex: str | None = Field(None, pattern=r"^#[0-9A-Fa-f]{6}$")
    price: Decimal = Field(ge=0, decimal_places=2)
    compare_at_price: Decimal | None = Field(None, ge=0, decimal_places=2)
    stock_quantity: int = Field(default=0, ge=0)
    low_stock_threshold: int = Field(default=5, ge=0)
    weight: Decimal | None = Field(None, ge=0)
    is_active: bool = True

    @field_validator("compare_at_price")
    @classmethod
    def compare_price_must_be_higher(cls, v: Decimal | None, info) -> Decimal | None:
        if v is not None and "price" in info.data and v < info.data["price"]:
            raise ValueError("compare_at_price must be >= price")
        return v


class VariantUpdate(BaseModel):
    sku: str | None = Field(None, min_length=1, max_length=100)
    size: str | None = Field(None, max_length=20)
    color: str | None = Field(None, max_length=50)
    color_hex: str | None = Field(None, pattern=r"^#[0-9A-Fa-f]{6}$")
    price: Decimal | None = Field(None, ge=0, decimal_places=2)
    compare_at_price: Decimal | None = Field(None, ge=0, decimal_places=2)
    low_stock_threshold: int | None = Field(None, ge=0)
    weight: Decimal | None = None
    is_active: bool | None = None


class VariantResponse(BaseModel):
    model_config = {"from_attributes": True}

    id: str
    product_id: str
    sku: str
    size: str
    color: str
    color_hex: str | None
    price: Decimal
    compare_at_price: Decimal | None
    stock_quantity: int
    reserved_quantity: int
    available_quantity: int
    low_stock_threshold: int
    weight: Decimal | None
    is_active: bool


class InventoryAdjustRequest(BaseModel):
    quantity: int
    notes: str | None = Field(None, max_length=500)

    @field_validator("quantity")
    @classmethod
    def quantity_not_zero(cls, v: int) -> int:
        if v == 0:
            raise ValueError("Adjustment quantity cannot be zero")
        return v


# ===========================
# Product Image Schemas
# ===========================

class ProductImageResponse(BaseModel):
    model_config = {"from_attributes": True}

    id: str
    url: str
    alt_text: str | None
    position: int
    is_primary: bool


# ===========================
# Product Schemas
# ===========================

class ProductCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    slug: str = Field(min_length=1, max_length=300, pattern=r"^[a-z0-9-]+$")
    description: str | None = None
    short_description: str | None = Field(None, max_length=500)
    category_id: str | None = None
    gender: str | None = None
    price: Decimal = Field(ge=0, decimal_places=2)
    compare_at_price: Decimal | None = Field(None, ge=0, decimal_places=2)
    sku: str = Field(min_length=1, max_length=100)
    material: str | None = Field(None, max_length=255)
    care_instructions: str | None = None
    is_featured: bool = False
    seo_title: str | None = Field(None, max_length=200)
    seo_description: str | None = Field(None, max_length=500)
    variants: list[VariantCreate] = Field(default_factory=list)

    @field_validator("gender")
    @classmethod
    def valid_gender(cls, v: str | None) -> str | None:
        if v and v not in ("men", "women", "unisex", "kids"):
            raise ValueError("gender must be one of: men, women, unisex, kids")
        return v


class ProductUpdate(BaseModel):
    name: str | None = Field(None, min_length=1, max_length=255)
    slug: str | None = Field(None, pattern=r"^[a-z0-9-]+$")
    description: str | None = None
    short_description: str | None = None
    category_id: str | None = None
    gender: str | None = None
    price: Decimal | None = Field(None, ge=0, decimal_places=2)
    compare_at_price: Decimal | None = None
    sku: str | None = Field(None, max_length=100)
    material: str | None = None
    care_instructions: str | None = None
    is_featured: bool | None = None
    seo_title: str | None = None
    seo_description: str | None = None


class ProductSummaryResponse(BaseModel):
    """Lightweight product for listing pages."""
    model_config = {"from_attributes": True}

    id: str
    name: str
    slug: str
    short_description: str | None
    price: Decimal
    compare_at_price: Decimal | None
    status: str
    is_featured: bool
    gender: str | None
    average_rating: float | None = None
    review_count: int = 0
    primary_image: str | None = None
    available_sizes: list[str] = []
    available_colors: list[str] = []


class ProductDetailResponse(BaseModel):
    """Full product detail including variants and images."""
    model_config = {"from_attributes": True}

    id: str
    name: str
    slug: str
    description: str | None
    short_description: str | None
    category_id: str | None
    category: CategoryResponse | None = None
    gender: str | None
    price: Decimal
    compare_at_price: Decimal | None
    sku: str
    material: str | None
    care_instructions: str | None
    status: str
    is_featured: bool
    seo_title: str | None
    seo_description: str | None
    variants: list[VariantResponse] = []
    images: list[ProductImageResponse] = []
    average_rating: float | None = None
    review_count: int = 0


# ===========================
# Search / Filter Schemas
# ===========================

class ProductFilterParams(BaseModel):
    q: str | None = None
    category: str | None = None
    collection: str | None = None
    min_price: Decimal | None = Field(None, ge=0)
    max_price: Decimal | None = Field(None, ge=0)
    size: list[str] | None = None
    color: list[str] | None = None
    gender: str | None = None
    availability: str | None = None
    sort: str = "newest"
    page: int = Field(default=1, ge=1)
    limit: int = Field(default=24, ge=1, le=100)

    @field_validator("sort")
    @classmethod
    def valid_sort(cls, v: str) -> str:
        allowed = ("newest", "price_asc", "price_desc", "popular", "rating")
        if v not in allowed:
            raise ValueError(f"sort must be one of: {', '.join(allowed)}")
        return v
