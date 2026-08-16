"""
Order, payment, and shipping models.

orders         — purchase record with immutable address/price snapshots
order_items    — line items with snapshot of product data at purchase time
payments       — payment intent/record per order
shipments      — fulfilment records with tracking
shipping_methods / zones / rates — shipping configuration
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
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import BaseModel


class ShippingMethod(Base, BaseModel):
    """Named shipping method (Standard, Express, Overnight)."""

    __tablename__ = "shipping_methods"

    name: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[str | None] = mapped_column(String(255), nullable=True)
    estimated_days_min: Mapped[int | None] = mapped_column(Integer, nullable=True)
    estimated_days_max: Mapped[int | None] = mapped_column(Integer, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    position: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    # Relationships
    rates: Mapped[list["ShippingRate"]] = relationship(
        "ShippingRate", back_populates="method", cascade="all, delete-orphan"
    )


class ShippingZone(Base, BaseModel):
    """Geographic shipping zone (e.g. Domestic, EU, International)."""

    __tablename__ = "shipping_zones"

    name: Mapped[str] = mapped_column(String(100), nullable=False)
    countries: Mapped[str] = mapped_column(
        Text, nullable=False, comment="Comma-separated ISO country codes"
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    # Relationships
    rates: Mapped[list["ShippingRate"]] = relationship(
        "ShippingRate", back_populates="zone", cascade="all, delete-orphan"
    )


class ShippingRate(Base, BaseModel):
    """Price for a method in a zone, with optional weight/order-value brackets."""

    __tablename__ = "shipping_rates"
    __table_args__ = (
        CheckConstraint("rate >= 0", name="ck_shipping_rate_non_negative"),
        CheckConstraint(
            "free_above IS NULL OR free_above >= 0", name="ck_shipping_free_above_non_negative"
        ),
    )

    method_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("shipping_methods.id", ondelete="CASCADE"), nullable=False
    )
    zone_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("shipping_zones.id", ondelete="CASCADE"), nullable=False
    )
    rate: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    free_above: Mapped[Decimal | None] = mapped_column(
        Numeric(10, 2), nullable=True, comment="Free shipping when order total >= this value"
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    # Relationships
    method: Mapped["ShippingMethod"] = relationship("ShippingMethod", back_populates="rates")
    zone: Mapped["ShippingZone"] = relationship("ShippingZone", back_populates="rates")


class Order(Base, BaseModel):
    """
    A completed purchase.

    CRITICAL: Address and price data are SNAPSHOTS at time of purchase.
    Changing a product later must NOT affect historical orders.
    """

    __tablename__ = "orders"
    __table_args__ = (
        CheckConstraint("subtotal >= 0", name="ck_order_subtotal_non_negative"),
        CheckConstraint("total_amount >= 0", name="ck_order_total_non_negative"),
    )

    profile_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("profiles.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    order_number: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, index=True)

    # Status
    status: Mapped[str] = mapped_column(
        String(30),
        CheckConstraint(
            "status IN ('pending','confirmed','processing','shipped','delivered',"
            "'cancelled','returned','refunded')",
            name="ck_order_status",
        ),
        default="pending",
        nullable=False,
        index=True,
    )
    payment_status: Mapped[str] = mapped_column(
        String(30),
        CheckConstraint(
            "payment_status IN ('pending','processing','succeeded','failed',"
            "'refunded','partially_refunded')",
            name="ck_order_payment_status",
        ),
        default="pending",
        nullable=False,
        index=True,
    )

    # Totals — DECIMAL, never float
    subtotal: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    shipping_amount: Mapped[Decimal] = mapped_column(
        Numeric(10, 2), default=Decimal("0.00"), nullable=False
    )
    tax_amount: Mapped[Decimal] = mapped_column(
        Numeric(10, 2), default=Decimal("0.00"), nullable=False
    )
    discount_amount: Mapped[Decimal] = mapped_column(
        Numeric(10, 2), default=Decimal("0.00"), nullable=False
    )
    total_amount: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)

    # Coupon reference (snapshot kept in metadata, coupon can be deleted)
    coupon_code: Mapped[str | None] = mapped_column(String(50), nullable=True)

    # Address SNAPSHOTS — not FK, deliberately denormalised
    shipping_full_name: Mapped[str] = mapped_column(String(255), nullable=False)
    shipping_address_line_1: Mapped[str] = mapped_column(String(255), nullable=False)
    shipping_address_line_2: Mapped[str | None] = mapped_column(String(255), nullable=True)
    shipping_city: Mapped[str] = mapped_column(String(100), nullable=False)
    shipping_state: Mapped[str | None] = mapped_column(String(100), nullable=True)
    shipping_postal_code: Mapped[str] = mapped_column(String(20), nullable=False)
    shipping_country: Mapped[str] = mapped_column(String(2), nullable=False)
    shipping_phone: Mapped[str | None] = mapped_column(String(50), nullable=True)

    billing_full_name: Mapped[str] = mapped_column(String(255), nullable=False)
    billing_address_line_1: Mapped[str] = mapped_column(String(255), nullable=False)
    billing_address_line_2: Mapped[str | None] = mapped_column(String(255), nullable=True)
    billing_city: Mapped[str] = mapped_column(String(100), nullable=False)
    billing_state: Mapped[str | None] = mapped_column(String(100), nullable=True)
    billing_postal_code: Mapped[str] = mapped_column(String(20), nullable=False)
    billing_country: Mapped[str] = mapped_column(String(2), nullable=False)

    # Shipping method snapshot
    shipping_method_name: Mapped[str | None] = mapped_column(String(100), nullable=True)

    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Relationships
    items: Mapped[list["OrderItem"]] = relationship(
        "OrderItem", back_populates="order", cascade="all, delete-orphan"
    )
    payments: Mapped[list["Payment"]] = relationship("Payment", back_populates="order")
    shipments: Mapped[list["Shipment"]] = relationship("Shipment", back_populates="order")
    returns: Mapped[list["Return"]] = relationship("Return", back_populates="order")

    def __repr__(self) -> str:
        return f"<Order {self.order_number}>"


class OrderItem(Base, BaseModel):
    """
    Line item in an order — all product data snapshotted at purchase.
    Never re-fetch from the product catalog for historical orders.
    """

    __tablename__ = "order_items"
    __table_args__ = (
        CheckConstraint("quantity > 0", name="ck_order_item_quantity_positive"),
        CheckConstraint("unit_price >= 0", name="ck_order_item_price_non_negative"),
    )

    order_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("orders.id", ondelete="CASCADE"), nullable=False, index=True
    )

    # Product references (kept for traceability but NOT used for display)
    product_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    variant_id: Mapped[str | None] = mapped_column(String(36), nullable=True)

    # SNAPSHOTS — these never change even if the catalog does
    product_name: Mapped[str] = mapped_column(String(255), nullable=False)
    product_sku: Mapped[str] = mapped_column(String(100), nullable=False)
    size: Mapped[str] = mapped_column(String(20), nullable=False)
    color: Mapped[str] = mapped_column(String(50), nullable=False)
    image_url: Mapped[str | None] = mapped_column(String(500), nullable=True)

    quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    unit_price: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    total_price: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)

    # Relationships
    order: Mapped["Order"] = relationship("Order", back_populates="items")


class Payment(Base, BaseModel):
    """
    Payment record for an order.
    Mirrors the state of the payment provider (Stripe).
    State is ONLY updated from verified webhooks — never from the frontend.
    """

    __tablename__ = "payments"

    order_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("orders.id", ondelete="RESTRICT"), nullable=False, index=True
    )

    # Provider data
    provider: Mapped[str] = mapped_column(
        String(50), default="stripe", nullable=False
    )
    provider_payment_id: Mapped[str | None] = mapped_column(
        String(255), unique=True, nullable=True, index=True,
        comment="Stripe PaymentIntent ID"
    )
    provider_client_secret: Mapped[str | None] = mapped_column(
        String(500), nullable=True, comment="Stripe client secret for frontend confirmation"
    )

    status: Mapped[str] = mapped_column(
        String(30),
        CheckConstraint(
            "status IN ('pending','processing','succeeded','failed','refunded','partially_refunded')",
            name="ck_payment_status",
        ),
        default="pending",
        nullable=False,
        index=True,
    )

    amount: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    refunded_amount: Mapped[Decimal] = mapped_column(
        Numeric(10, 2), default=Decimal("0.00"), nullable=False
    )
    currency: Mapped[str] = mapped_column(String(3), default="USD", nullable=False)

    # Idempotency
    idempotency_key: Mapped[str | None] = mapped_column(
        String(255), unique=True, nullable=True, index=True
    )

    # Webhook event ID for deduplication
    last_webhook_event_id: Mapped[str | None] = mapped_column(String(255), nullable=True)

    # Relationships
    order: Mapped["Order"] = relationship("Order", back_populates="payments")


class Shipment(Base, BaseModel):
    """Fulfilment / shipment record for an order."""

    __tablename__ = "shipments"

    order_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("orders.id", ondelete="RESTRICT"), nullable=False, index=True
    )

    status: Mapped[str] = mapped_column(
        String(30),
        CheckConstraint(
            "status IN ('pending','processing','shipped','in_transit',"
            "'out_for_delivery','delivered','failed','returned')",
            name="ck_shipment_status",
        ),
        default="pending",
        nullable=False,
        index=True,
    )

    carrier: Mapped[str | None] = mapped_column(String(100), nullable=True)
    tracking_number: Mapped[str | None] = mapped_column(String(255), nullable=True, index=True)
    tracking_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    estimated_delivery: Mapped[str | None] = mapped_column(
        String(20), nullable=True, comment="ISO date string"
    )
    notes: Mapped[str | None] = mapped_column(String(500), nullable=True)

    # Relationships
    order: Mapped["Order"] = relationship("Order", back_populates="shipments")
