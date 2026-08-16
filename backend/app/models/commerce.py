"""
Commerce support models.

coupons       — discount codes with full rule set
coupon_usages — per-customer usage tracking for limits
returns       — return requests and events
return_items  — line items in a return
reviews       — verified purchase reviews
notifications — in-app notifications per user
"""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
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


# ===========================
# Coupons
# ===========================

class Coupon(Base, BaseModel):
    """
    Discount coupon with configurable rules.
    Supports: percentage, fixed amount, free shipping.
    """

    __tablename__ = "coupons"
    __table_args__ = (
        CheckConstraint("discount_value >= 0", name="ck_coupon_discount_non_negative"),
        CheckConstraint(
            "minimum_order_amount IS NULL OR minimum_order_amount >= 0",
            name="ck_coupon_min_order_non_negative",
        ),
        CheckConstraint(
            "usage_limit IS NULL OR usage_limit > 0", name="ck_coupon_usage_limit_positive"
        ),
        CheckConstraint(
            "per_customer_limit IS NULL OR per_customer_limit > 0",
            name="ck_coupon_per_customer_limit_positive",
        ),
    )

    code: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, index=True)
    description: Mapped[str | None] = mapped_column(String(255), nullable=True)

    discount_type: Mapped[str] = mapped_column(
        String(20),
        CheckConstraint(
            "discount_type IN ('percentage','fixed','free_shipping')",
            name="ck_coupon_type",
        ),
        nullable=False,
    )
    discount_value: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    maximum_discount: Mapped[Decimal | None] = mapped_column(
        Numeric(10, 2), nullable=True, comment="Cap for percentage discounts"
    )

    minimum_order_amount: Mapped[Decimal | None] = mapped_column(Numeric(10, 2), nullable=True)

    # Usage limits
    usage_limit: Mapped[int | None] = mapped_column(Integer, nullable=True)
    usage_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    per_customer_limit: Mapped[int | None] = mapped_column(Integer, nullable=True)

    # Validity
    starts_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    # Restrictions (comma-separated IDs — kept simple; extend as needed)
    product_ids: Mapped[str | None] = mapped_column(
        Text, nullable=True, comment="CSV of product_ids — NULL means all"
    )
    category_ids: Mapped[str | None] = mapped_column(
        Text, nullable=True, comment="CSV of category_ids — NULL means all"
    )

    # Relationships
    usages: Mapped[list["CouponUsage"]] = relationship(
        "CouponUsage", back_populates="coupon", cascade="all, delete-orphan"
    )


class CouponUsage(Base, BaseModel):
    """Records each time a coupon was used by a customer."""

    __tablename__ = "coupon_usages"
    __table_args__ = (
        UniqueConstraint("coupon_id", "order_id", name="uq_coupon_usage_order"),
    )

    coupon_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("coupons.id", ondelete="CASCADE"), nullable=False, index=True
    )
    profile_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("profiles.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    order_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("orders.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    discount_amount: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)

    # Relationships
    coupon: Mapped["Coupon"] = relationship("Coupon", back_populates="usages")


# ===========================
# Returns
# ===========================

class Return(Base, BaseModel):
    """
    Return / refund request from a customer.
    Follows the flow: requested → approved/rejected → shipped → inspected → refunded
    """

    __tablename__ = "returns"

    order_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("orders.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    profile_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("profiles.id", ondelete="RESTRICT"), nullable=False, index=True
    )

    status: Mapped[str] = mapped_column(
        String(30),
        CheckConstraint(
            "status IN ('requested','approved','rejected','shipped','inspected',"
            "'refunded','partially_refunded','replacement_sent')",
            name="ck_return_status",
        ),
        default="requested",
        nullable=False,
        index=True,
    )

    reason: Mapped[str] = mapped_column(String(500), nullable=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Refund
    refund_amount: Mapped[Decimal | None] = mapped_column(Numeric(10, 2), nullable=True)
    refund_method: Mapped[str | None] = mapped_column(String(50), nullable=True)
    provider_refund_id: Mapped[str | None] = mapped_column(String(255), nullable=True)

    # Return tracking
    return_tracking_number: Mapped[str | None] = mapped_column(String(255), nullable=True)

    # Relationships
    order: Mapped["Order"] = relationship("Order", back_populates="returns")
    items: Mapped[list["ReturnItem"]] = relationship(
        "ReturnItem", back_populates="return_request", cascade="all, delete-orphan"
    )
    events: Mapped[list["ReturnEvent"]] = relationship(
        "ReturnEvent", back_populates="return_request", cascade="all, delete-orphan"
    )


class ReturnItem(Base, BaseModel):
    """Line item within a return request."""

    __tablename__ = "return_items"
    __table_args__ = (
        CheckConstraint("quantity > 0", name="ck_return_item_quantity_positive"),
    )

    return_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("returns.id", ondelete="CASCADE"), nullable=False, index=True
    )
    order_item_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("order_items.id", ondelete="RESTRICT"), nullable=False
    )
    quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    reason: Mapped[str | None] = mapped_column(String(255), nullable=True)
    condition: Mapped[str | None] = mapped_column(
        String(50), nullable=True, comment="new_with_tags | good | damaged"
    )

    # Relationships
    return_request: Mapped["Return"] = relationship("Return", back_populates="items")


class ReturnEvent(Base, BaseModel):
    """Audit trail for return status changes."""

    __tablename__ = "return_events"

    return_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("returns.id", ondelete="CASCADE"), nullable=False, index=True
    )
    status: Mapped[str] = mapped_column(String(30), nullable=False)
    notes: Mapped[str | None] = mapped_column(String(500), nullable=True)
    performed_by: Mapped[str | None] = mapped_column(String(36), nullable=True)

    # Relationships
    return_request: Mapped["Return"] = relationship("Return", back_populates="events")


# ===========================
# Reviews
# ===========================

class Review(Base, BaseModel):
    """
    Product review — only customers who purchased can post verified reviews.
    All reviews go through moderation before display.
    """

    __tablename__ = "reviews"
    __table_args__ = (
        UniqueConstraint("product_id", "profile_id", name="uq_review_product_profile"),
        CheckConstraint("rating >= 1 AND rating <= 5", name="ck_review_rating_range"),
    )

    product_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("products.id", ondelete="CASCADE"), nullable=False, index=True
    )
    profile_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("profiles.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    order_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("orders.id", ondelete="SET NULL"), nullable=True,
        comment="Used to verify purchase"
    )

    rating: Mapped[int] = mapped_column(Integer, nullable=False)
    title: Mapped[str | None] = mapped_column(String(255), nullable=True)
    body: Mapped[str | None] = mapped_column(Text, nullable=True)
    reviewer_name: Mapped[str] = mapped_column(String(100), nullable=False)

    is_verified_purchase: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_approved: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)
    moderated_by: Mapped[str | None] = mapped_column(String(36), nullable=True)

    def __repr__(self) -> str:
        return f"<Review {self.product_id} rating={self.rating}>"


# ===========================
# Notifications
# ===========================

class Notification(Base, BaseModel):
    """In-app notification for a user."""

    __tablename__ = "notifications"

    profile_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("profiles.id", ondelete="CASCADE"), nullable=False, index=True
    )
    type: Mapped[str] = mapped_column(
        String(50),
        CheckConstraint(
            "type IN ('order_confirmed','payment_success','order_shipped','order_delivered',"
            "'refund','return_update','security_alert','promotion')",
            name="ck_notification_type",
        ),
        nullable=False,
        index=True,
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    is_read: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)
    reference_type: Mapped[str | None] = mapped_column(String(50), nullable=True)
    reference_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    data: Mapped[str | None] = mapped_column(Text, nullable=True, comment="JSON payload")
