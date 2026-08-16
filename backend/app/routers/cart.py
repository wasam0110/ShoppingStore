"""
Cart, Wishlist, Checkout, and Address router — /api/v1/cart, /api/v1/wishlist,
/api/v1/checkout, /api/v1/addresses
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, Header, Request
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.responses import success_response
from app.dependencies.auth import CurrentUser, require_authenticated_user
from app.models.auth import Profile
from app.models.address import Address
from app.schemas.cart import AddToCartRequest, UpdateCartItemRequest
from app.schemas.order import (
    AddressCreate,
    AddressUpdate,
    CheckoutRequest,
)
from app.services.cart import CartService, WishlistService
from app.services.checkout import CheckoutService

router = APIRouter(tags=["cart"])

# ===========================
# Cart
# ===========================

@router.get("/cart")
async def get_cart(
    current_user: CurrentUser,
    db: Session = Depends(get_db),
) -> dict:
    """Get the authenticated user's cart."""
    service = CartService(db)
    cart = service.get_cart(current_user)
    return success_response(data=cart.model_dump())


@router.post("/cart/items")
async def add_to_cart(
    body: AddToCartRequest,
    current_user: CurrentUser,
    db: Session = Depends(get_db),
) -> dict:
    """Add an item to the cart. Stock is validated server-side."""
    service = CartService(db)
    cart = service.add_item(
        current_user, body.product_id, body.variant_id, body.quantity
    )
    return success_response(data=cart.model_dump(), message="Item added to cart")


@router.patch("/cart/items/{item_id}")
async def update_cart_item(
    item_id: str,
    body: UpdateCartItemRequest,
    current_user: CurrentUser,
    db: Session = Depends(get_db),
) -> dict:
    """Update cart item quantity."""
    service = CartService(db)
    cart = service.update_quantity(current_user, item_id, body.quantity)
    return success_response(data=cart.model_dump(), message="Cart updated")


@router.delete("/cart/items/{item_id}")
async def remove_cart_item(
    item_id: str,
    current_user: CurrentUser,
    db: Session = Depends(get_db),
) -> dict:
    """Remove an item from the cart."""
    service = CartService(db)
    cart = service.remove_item(current_user, item_id)
    return success_response(data=cart.model_dump(), message="Item removed")


@router.delete("/cart")
async def clear_cart(
    current_user: CurrentUser,
    db: Session = Depends(get_db),
) -> dict:
    """Clear all items from the cart."""
    service = CartService(db)
    cart = service.clear_cart(current_user)
    return success_response(data=cart.model_dump(), message="Cart cleared")


@router.get("/cart/validate")
async def validate_cart(
    current_user: CurrentUser,
    db: Session = Depends(get_db),
) -> dict:
    """
    Validate cart before checkout.
    Returns current prices and stock status for each item.
    """
    service = CartService(db)
    result = service.validate_cart_for_checkout(current_user)
    return success_response(data=result)


# ===========================
# Wishlist
# ===========================

@router.get("/wishlist")
async def get_wishlist(
    current_user: CurrentUser,
    db: Session = Depends(get_db),
) -> dict:
    service = WishlistService(db)
    items = service.get_wishlist(current_user)
    return success_response(data=[i.model_dump() for i in items])


@router.post("/wishlist/items/{product_id}")
async def add_to_wishlist(
    product_id: str,
    current_user: CurrentUser,
    db: Session = Depends(get_db),
) -> dict:
    service = WishlistService(db)
    items = service.add_product(current_user, product_id)
    return success_response(data=[i.model_dump() for i in items], message="Added to wishlist")


@router.delete("/wishlist/items/{product_id}")
async def remove_from_wishlist(
    product_id: str,
    current_user: CurrentUser,
    db: Session = Depends(get_db),
) -> dict:
    service = WishlistService(db)
    items = service.remove_product(current_user, product_id)
    return success_response(data=[i.model_dump() for i in items], message="Removed from wishlist")


# ===========================
# Checkout
# ===========================

@router.post("/checkout")
async def create_checkout(
    body: CheckoutRequest,
    current_user: CurrentUser,
    db: Session = Depends(get_db),
) -> dict:
    """
    Create an order from the cart.
    Validates all items, reserves inventory, creates payment intent.
    Returns client_secret for Stripe payment confirmation.

    Never trusts prices or totals from the frontend.
    """
    service = CheckoutService(db)
    result = service.create_order(current_user, body)
    return success_response(
        data=result,
        message="Order created — complete payment to confirm",
    )


@router.post("/coupons/validate")
async def validate_coupon(
    coupon_code: str,
    subtotal: float,
    current_user: CurrentUser,
    db: Session = Depends(get_db),
) -> dict:
    """Validate a coupon code and return the discount amount."""
    from decimal import Decimal
    from app.models.commerce import Coupon

    coupon = (
        db.query(Coupon)
        .filter(Coupon.code == coupon_code.upper(), Coupon.is_active)
        .first()
    )
    if not coupon:
        return success_response(
            data={"is_valid": False, "message": "Invalid coupon code"}
        )

    from datetime import datetime, timezone
    now = datetime.now(timezone.utc)
    if coupon.expires_at and coupon.expires_at < now:
        return success_response(
            data={"is_valid": False, "message": "This coupon has expired"}
        )

    if coupon.minimum_order_amount and Decimal(str(subtotal)) < coupon.minimum_order_amount:
        return success_response(
            data={
                "is_valid": False,
                "message": f"Minimum order of ${coupon.minimum_order_amount} required",
            }
        )

    discount = Decimal("0.00")
    if coupon.discount_type == "percentage":
        discount = (Decimal(str(subtotal)) * coupon.discount_value / 100).quantize(
            Decimal("0.01")
        )
        if coupon.maximum_discount:
            discount = min(discount, coupon.maximum_discount)
    elif coupon.discount_type == "fixed":
        discount = min(coupon.discount_value, Decimal(str(subtotal)))

    return success_response(
        data={
            "is_valid": True,
            "coupon_code": coupon.code,
            "discount_type": coupon.discount_type,
            "discount_value": float(coupon.discount_value),
            "discount_amount": float(discount),
            "message": f"Coupon applied — ${discount} off",
        }
    )


# ===========================
# Addresses
# ===========================

@router.get("/addresses")
async def list_addresses(
    current_user: CurrentUser,
    db: Session = Depends(get_db),
) -> dict:
    """Get all saved addresses for the current user."""
    addresses = (
        db.query(Address)
        .filter(Address.profile_id == current_user.id)
        .order_by(Address.is_default.desc(), Address.created_at.desc())
        .all()
    )
    return success_response(data=[_serialize_address(a) for a in addresses])


@router.post("/addresses")
async def create_address(
    body: AddressCreate,
    current_user: CurrentUser,
    db: Session = Depends(get_db),
) -> dict:
    """Create a new address for the current user."""
    import uuid as uuid_module

    if body.is_default:
        # Unset other defaults
        db.query(Address).filter(
            Address.profile_id == current_user.id
        ).update({"is_default": False})

    address = Address(
        id=str(uuid_module.uuid4()),
        profile_id=current_user.id,
        **body.model_dump(),
    )
    db.add(address)
    db.commit()
    db.refresh(address)
    return success_response(data=_serialize_address(address), message="Address created")


@router.get("/addresses/{address_id}")
async def get_address(
    address_id: str,
    current_user: CurrentUser,
    db: Session = Depends(get_db),
) -> dict:
    """Get a specific address — only the owner can access."""
    address = _get_address_or_403(db, address_id, current_user.id)
    return success_response(data=_serialize_address(address))


@router.patch("/addresses/{address_id}")
async def update_address(
    address_id: str,
    body: AddressUpdate,
    current_user: CurrentUser,
    db: Session = Depends(get_db),
) -> dict:
    address = _get_address_or_403(db, address_id, current_user.id)
    updates = body.model_dump(exclude_unset=True)

    if updates.get("is_default"):
        db.query(Address).filter(
            Address.profile_id == current_user.id,
            Address.id != address_id,
        ).update({"is_default": False})

    for key, value in updates.items():
        setattr(address, key, value)

    db.commit()
    db.refresh(address)
    return success_response(data=_serialize_address(address), message="Address updated")


@router.delete("/addresses/{address_id}")
async def delete_address(
    address_id: str,
    current_user: CurrentUser,
    db: Session = Depends(get_db),
) -> dict:
    address = _get_address_or_403(db, address_id, current_user.id)
    db.delete(address)
    db.commit()
    return success_response(message="Address deleted")


@router.post("/addresses/{address_id}/default")
async def set_default_address(
    address_id: str,
    current_user: CurrentUser,
    db: Session = Depends(get_db),
) -> dict:
    address = _get_address_or_403(db, address_id, current_user.id)
    db.query(Address).filter(Address.profile_id == current_user.id).update(
        {"is_default": False}
    )
    address.is_default = True
    db.commit()
    return success_response(message="Default address updated")


# ===========================
# Helpers
# ===========================

def _get_address_or_403(db: Session, address_id: str, profile_id: str) -> Address:
    from app.core.exceptions import NotFoundError, PermissionDeniedError

    address = db.query(Address).filter(Address.id == address_id).first()
    if not address:
        raise NotFoundError("Address", address_id)
    if address.profile_id != profile_id:
        raise PermissionDeniedError("You do not have access to this address")
    return address


def _serialize_address(address: Address) -> dict:
    return {
        "id": address.id,
        "full_name": address.full_name,
        "address_line_1": address.address_line_1,
        "address_line_2": address.address_line_2,
        "city": address.city,
        "state": address.state,
        "postal_code": address.postal_code,
        "country": address.country,
        "phone": address.phone,
        "is_default": address.is_default,
    }
