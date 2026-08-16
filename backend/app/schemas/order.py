"""Checkout and Order Pydantic v2 schemas."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, Field


# ===========================
# Checkout
# ===========================

class CheckoutAddressInput(BaseModel):
    full_name: str = Field(min_length=1, max_length=255)
    address_line_1: str = Field(min_length=1, max_length=255)
    address_line_2: str | None = Field(None, max_length=255)
    city: str = Field(min_length=1, max_length=100)
    state: str | None = Field(None, max_length=100)
    postal_code: str = Field(min_length=1, max_length=20)
    country: str = Field(min_length=2, max_length=2)
    phone: str | None = Field(None, max_length=50)


class CheckoutRequest(BaseModel):
    shipping_address: CheckoutAddressInput
    billing_address: CheckoutAddressInput | None = None  # defaults to shipping
    shipping_method_id: str | None = None
    coupon_code: str | None = None
    idempotency_key: str = Field(min_length=1, max_length=255)


class CheckoutSummaryResponse(BaseModel):
    """Pre-checkout summary for the confirmation UI."""
    items: list[dict]
    subtotal: Decimal
    shipping_amount: Decimal
    tax_amount: Decimal
    discount_amount: Decimal
    total_amount: Decimal
    coupon_applied: str | None = None
    errors: list[str] = []


class CreatePaymentIntentResponse(BaseModel):
    client_secret: str
    payment_id: str
    order_id: str
    amount: Decimal
    currency: str


# ===========================
# Orders
# ===========================

class OrderItemResponse(BaseModel):
    model_config = {"from_attributes": True}

    id: str
    product_name: str
    product_sku: str
    size: str
    color: str
    quantity: int
    unit_price: Decimal
    total_price: Decimal
    image_url: str | None


class OrderAddressResponse(BaseModel):
    full_name: str
    address_line_1: str
    address_line_2: str | None
    city: str
    state: str | None
    postal_code: str
    country: str
    phone: str | None


class OrderResponse(BaseModel):
    model_config = {"from_attributes": True}

    id: str
    order_number: str
    status: str
    payment_status: str
    items: list[OrderItemResponse]
    subtotal: Decimal
    shipping_amount: Decimal
    tax_amount: Decimal
    discount_amount: Decimal
    total_amount: Decimal
    shipping_address: OrderAddressResponse
    billing_address: OrderAddressResponse
    tracking_number: str | None
    tracking_url: str | None
    coupon_code: str | None
    notes: str | None
    created_at: datetime
    updated_at: datetime


class OrderStatusUpdateRequest(BaseModel):
    status: str
    notes: str | None = None


class RefundRequest(BaseModel):
    amount: Decimal = Field(gt=0)
    reason: str | None = Field(None, max_length=500)


class ShipmentCreateRequest(BaseModel):
    carrier: str | None = None
    tracking_number: str | None = None
    tracking_url: str | None = None
    estimated_delivery: str | None = None
    notes: str | None = None


# ===========================
# Address
# ===========================

class AddressCreate(BaseModel):
    full_name: str = Field(min_length=1, max_length=255)
    address_line_1: str = Field(min_length=1, max_length=255)
    address_line_2: str | None = Field(None, max_length=255)
    city: str = Field(min_length=1, max_length=100)
    state: str | None = Field(None, max_length=100)
    postal_code: str = Field(min_length=1, max_length=20)
    country: str = Field(min_length=2, max_length=2)
    phone: str | None = Field(None, max_length=50)
    is_default: bool = False


class AddressUpdate(BaseModel):
    full_name: str | None = Field(None, max_length=255)
    address_line_1: str | None = Field(None, max_length=255)
    address_line_2: str | None = None
    city: str | None = Field(None, max_length=100)
    state: str | None = None
    postal_code: str | None = Field(None, max_length=20)
    country: str | None = Field(None, min_length=2, max_length=2)
    phone: str | None = None
    is_default: bool | None = None


class AddressResponse(BaseModel):
    model_config = {"from_attributes": True}

    id: str
    full_name: str
    address_line_1: str
    address_line_2: str | None
    city: str
    state: str | None
    postal_code: str
    country: str
    phone: str | None
    is_default: bool
