"""
Product catalog models.

categories         — hierarchical product categories
collections        — curated groupings (New Arrivals, Essentials, …)
products           — main product entity
product_variants   — size/colour combinations; inventory tracked here
product_images     — ordered image gallery per product
collection_products — M:M products ↔ collections
"""

from __future__ import annotations

from decimal import Decimal

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import BaseModel


class Category(Base, BaseModel):
    """
    Hierarchical product category.
    Supports self-referential parent/child via parent_id.
    """

    __tablename__ = "categories"

    name: Mapped[str] = mapped_column(String(100), nullable=False)
    slug: Mapped[str] = mapped_column(String(120), unique=True, nullable=False, index=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    image_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    parent_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("categories.id", ondelete="SET NULL"), nullable=True, index=True
    )
    position: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    seo_title: Mapped[str | None] = mapped_column(String(200), nullable=True)
    seo_description: Mapped[str | None] = mapped_column(String(500), nullable=True)

    # Relationships
    parent: Mapped["Category | None"] = relationship(
        "Category", remote_side="Category.id", back_populates="children"
    )
    children: Mapped[list["Category"]] = relationship("Category", back_populates="parent")
    products: Mapped[list["Product"]] = relationship("Product", back_populates="category")

    def __repr__(self) -> str:
        return f"<Category {self.slug}>"


class Collection(Base, BaseModel):
    """
    Curated product collection (e.g. New Arrivals, Oversized, Seasonal).
    Products can belong to many collections.
    """

    __tablename__ = "collections"

    name: Mapped[str] = mapped_column(String(100), nullable=False)
    slug: Mapped[str] = mapped_column(String(120), unique=True, nullable=False, index=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    image_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    position: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    seo_title: Mapped[str | None] = mapped_column(String(200), nullable=True)
    seo_description: Mapped[str | None] = mapped_column(String(500), nullable=True)

    # Relationships
    collection_products: Mapped[list["CollectionProduct"]] = relationship(
        "CollectionProduct", back_populates="collection", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<Collection {self.slug}>"


class Product(Base, BaseModel):
    """
    Single-brand product.
    Inventory is tracked at the variant level, not here.
    """

    __tablename__ = "products"
    __table_args__ = (
        CheckConstraint("price >= 0", name="ck_product_price_non_negative"),
        CheckConstraint(
            "compare_at_price IS NULL OR compare_at_price >= price",
            name="ck_product_compare_price",
        ),
    )

    name: Mapped[str] = mapped_column(String(255), nullable=False)
    slug: Mapped[str] = mapped_column(String(300), unique=True, nullable=False, index=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    short_description: Mapped[str | None] = mapped_column(String(500), nullable=True)

    # Categorisation
    category_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("categories.id", ondelete="SET NULL"), nullable=True, index=True
    )
    gender: Mapped[str | None] = mapped_column(
        String(20),
        CheckConstraint("gender IN ('men','women','unisex','kids')", name="ck_product_gender"),
        nullable=True,
    )

    # Pricing (base — variants may override)
    price: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    compare_at_price: Mapped[Decimal | None] = mapped_column(Numeric(10, 2), nullable=True)

    # Identifiers & attributes
    sku: Mapped[str] = mapped_column(String(100), unique=True, nullable=False, index=True)
    material: Mapped[str | None] = mapped_column(String(255), nullable=True)
    care_instructions: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Status
    status: Mapped[str] = mapped_column(
        String(20),
        CheckConstraint(
            "status IN ('draft','published','archived')", name="ck_product_status"
        ),
        default="draft",
        nullable=False,
        index=True,
    )
    is_featured: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)

    # SEO
    seo_title: Mapped[str | None] = mapped_column(String(200), nullable=True)
    seo_description: Mapped[str | None] = mapped_column(String(500), nullable=True)

    # Relationships
    category: Mapped["Category | None"] = relationship("Category", back_populates="products")
    variants: Mapped[list["ProductVariant"]] = relationship(
        "ProductVariant", back_populates="product", cascade="all, delete-orphan"
    )
    images: Mapped[list["ProductImage"]] = relationship(
        "ProductImage",
        back_populates="product",
        cascade="all, delete-orphan",
        order_by="ProductImage.position",
    )
    collection_products: Mapped[list["CollectionProduct"]] = relationship(
        "CollectionProduct", back_populates="product", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<Product {self.sku} — {self.name}>"


class ProductVariant(Base, BaseModel):
    """
    A specific size/colour variant of a product.
    Inventory is tracked here (stock_quantity, reserved_quantity).
    Price can override the parent product's price.
    """

    __tablename__ = "product_variants"
    __table_args__ = (
        UniqueConstraint("product_id", "size", "color", name="uq_variant_product_size_color"),
        CheckConstraint("price >= 0", name="ck_variant_price_non_negative"),
        CheckConstraint("stock_quantity >= 0", name="ck_variant_stock_non_negative"),
        CheckConstraint("reserved_quantity >= 0", name="ck_variant_reserved_non_negative"),
        CheckConstraint(
            "reserved_quantity <= stock_quantity",
            name="ck_variant_reserved_le_stock",
        ),
        CheckConstraint(
            "low_stock_threshold >= 0", name="ck_variant_threshold_non_negative"
        ),
    )

    product_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("products.id", ondelete="CASCADE"), nullable=False, index=True
    )

    sku: Mapped[str] = mapped_column(String(100), unique=True, nullable=False, index=True)
    size: Mapped[str] = mapped_column(String(20), nullable=False)
    color: Mapped[str] = mapped_column(String(50), nullable=False)
    color_hex: Mapped[str | None] = mapped_column(String(7), nullable=True)

    # Pricing — overrides product price if set
    price: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    compare_at_price: Mapped[Decimal | None] = mapped_column(Numeric(10, 2), nullable=True)

    # Inventory
    stock_quantity: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    reserved_quantity: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    low_stock_threshold: Mapped[int] = mapped_column(Integer, default=5, nullable=False)

    weight: Mapped[Decimal | None] = mapped_column(
        Numeric(8, 3), nullable=True, comment="Weight in kg"
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    # Relationships
    product: Mapped["Product"] = relationship("Product", back_populates="variants")
    inventory_transactions: Mapped[list["InventoryTransaction"]] = relationship(
        "InventoryTransaction", back_populates="variant"
    )

    @property
    def available_quantity(self) -> int:
        """Stock available for purchase (not reserved)."""
        return max(0, self.stock_quantity - self.reserved_quantity)

    @property
    def is_low_stock(self) -> bool:
        return 0 < self.available_quantity <= self.low_stock_threshold

    @property
    def is_out_of_stock(self) -> bool:
        return self.available_quantity == 0

    def __repr__(self) -> str:
        return f"<Variant {self.sku} {self.size}/{self.color}>"


class ProductImage(Base, BaseModel):
    """Ordered gallery image for a product."""

    __tablename__ = "product_images"

    product_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("products.id", ondelete="CASCADE"), nullable=False, index=True
    )
    url: Mapped[str] = mapped_column(String(500), nullable=False)
    alt_text: Mapped[str | None] = mapped_column(String(255), nullable=True)
    position: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    is_primary: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    # Relationships
    product: Mapped["Product"] = relationship("Product", back_populates="images")


class CollectionProduct(Base, BaseModel):
    """M:M join table between Collection and Product."""

    __tablename__ = "collection_products"
    __table_args__ = (
        UniqueConstraint("collection_id", "product_id", name="uq_collection_product"),
    )

    collection_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("collections.id", ondelete="CASCADE"), nullable=False, index=True
    )
    product_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("products.id", ondelete="CASCADE"), nullable=False, index=True
    )
    position: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    # Relationships
    collection: Mapped["Collection"] = relationship(
        "Collection", back_populates="collection_products"
    )
    product: Mapped["Product"] = relationship("Product", back_populates="collection_products")


class InventoryTransaction(Base, BaseModel):
    """
    Immutable audit log of every inventory change.
    Source of truth for why stock changed.

    Types: purchase | sale | reservation | release | adjustment | return
    """

    __tablename__ = "inventory_transactions"

    variant_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("product_variants.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    type: Mapped[str] = mapped_column(
        String(30),
        CheckConstraint(
            "type IN ('purchase','sale','reservation','release','adjustment','return')",
            name="ck_inv_tx_type",
        ),
        nullable=False,
        index=True,
    )
    quantity: Mapped[int] = mapped_column(Integer, nullable=False, comment="Positive or negative")
    stock_before: Mapped[int] = mapped_column(Integer, nullable=False)
    stock_after: Mapped[int] = mapped_column(Integer, nullable=False)
    reference_type: Mapped[str | None] = mapped_column(
        String(50), nullable=True, comment="order | return | adjustment"
    )
    reference_id: Mapped[str | None] = mapped_column(
        String(36), nullable=True, index=True, comment="order_id or return_id"
    )
    notes: Mapped[str | None] = mapped_column(String(500), nullable=True)
    performed_by: Mapped[str | None] = mapped_column(
        String(36), nullable=True, comment="profile_id of actor"
    )

    # Relationships
    variant: Mapped["ProductVariant"] = relationship(
        "ProductVariant", back_populates="inventory_transactions"
    )
