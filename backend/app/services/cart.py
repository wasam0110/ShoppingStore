"""
Cart and Wishlist service.

Cart is server-authoritative — prices and stock come from the database,
never from the frontend. The cart is validated at checkout.
"""

from __future__ import annotations

import uuid
from decimal import Decimal

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.exceptions import (
    CartError,
    InsufficientStockError,
    NotFoundError,
    ValidationError,
)
from app.core.logging import get_logger
from app.models.auth import Profile
from app.models.cart import Cart, CartItem, Wishlist, WishlistItem
from app.models.product import Product, ProductVariant
from app.schemas.cart import CartItemResponse, CartResponse, WishlistItemResponse

logger = get_logger(__name__)


class CartService:
    def __init__(self, db: Session) -> None:
        self.db = db

    # ===========================
    # Cart retrieval
    # ===========================

    def _get_or_create_cart(self, profile: Profile) -> Cart:
        """Get the user's cart or create one."""
        cart = self.db.query(Cart).filter(Cart.profile_id == profile.id).first()
        if not cart:
            cart = Cart(id=str(uuid.uuid4()), profile_id=profile.id)
            self.db.add(cart)
            self.db.flush()
        return cart

    def _enrich_item(self, item: CartItem) -> CartItemResponse:
        """Join product/variant data onto a cart item for the response."""
        variant = self.db.query(ProductVariant).filter(
            ProductVariant.id == item.variant_id
        ).first()
        product = self.db.query(Product).filter(Product.id == item.product_id).first()

        if not variant or not product:
            return CartItemResponse(
                id=item.id,
                cart_id=item.cart_id,
                product_id=item.product_id,
                variant_id=item.variant_id,
                quantity=item.quantity,
            )

        primary_image = next(
            (img.url for img in sorted(product.images, key=lambda i: i.position) if img.is_primary),
            next((img.url for img in product.images), None),
        )

        unit_price = variant.price
        return CartItemResponse(
            id=item.id,
            cart_id=item.cart_id,
            product_id=item.product_id,
            variant_id=item.variant_id,
            quantity=item.quantity,
            product_name=product.name,
            product_slug=product.slug,
            product_image=primary_image,
            sku=variant.sku,
            size=variant.size,
            color=variant.color,
            unit_price=unit_price,
            total_price=unit_price * item.quantity,
            available_quantity=variant.available_quantity,
        )

    def get_cart(self, profile: Profile) -> CartResponse:
        """Return the user's cart with enriched items."""
        cart = self._get_or_create_cart(profile)
        items = self.db.query(CartItem).filter(CartItem.cart_id == cart.id).all()
        enriched = [self._enrich_item(i) for i in items]

        subtotal = sum(i.total_price for i in enriched)
        item_count = sum(i.quantity for i in enriched)

        return CartResponse(
            id=cart.id,
            items=enriched,
            subtotal=subtotal,
            item_count=item_count,
        )

    # ===========================
    # Cart mutations
    # ===========================

    def add_item(
        self,
        profile: Profile,
        product_id: str,
        variant_id: str,
        quantity: int,
    ) -> CartResponse:
        """
        Add or increment an item in the cart.
        Validates product, variant, stock. Never trusts prices from frontend.
        """
        # Validate product
        product = (
            self.db.query(Product)
            .filter(Product.id == product_id, Product.status == "published")
            .first()
        )
        if not product:
            raise NotFoundError("Product", product_id)

        # Validate variant
        variant = (
            self.db.query(ProductVariant)
            .filter(
                ProductVariant.id == variant_id,
                ProductVariant.product_id == product_id,
                ProductVariant.is_active,
            )
            .first()
        )
        if not variant:
            raise NotFoundError("Product variant", variant_id)

        # Check stock
        if variant.available_quantity < quantity:
            raise InsufficientStockError(
                variant_id=variant_id,
                available=variant.available_quantity,
                requested=quantity,
            )

        cart = self._get_or_create_cart(profile)

        # Check if already in cart
        existing = (
            self.db.query(CartItem)
            .filter(CartItem.cart_id == cart.id, CartItem.variant_id == variant_id)
            .first()
        )

        if existing:
            new_quantity = existing.quantity + quantity
            if variant.available_quantity < new_quantity:
                raise InsufficientStockError(
                    variant_id=variant_id,
                    available=variant.available_quantity,
                    requested=new_quantity,
                )
            existing.quantity = new_quantity
        else:
            item = CartItem(
                id=str(uuid.uuid4()),
                cart_id=cart.id,
                product_id=product_id,
                variant_id=variant_id,
                quantity=quantity,
            )
            self.db.add(item)

        self.db.commit()
        return self.get_cart(profile)

    def update_quantity(
        self, profile: Profile, item_id: str, quantity: int
    ) -> CartResponse:
        """Update cart item quantity."""
        cart = self._get_or_create_cart(profile)
        item = (
            self.db.query(CartItem)
            .filter(CartItem.id == item_id, CartItem.cart_id == cart.id)
            .first()
        )
        if not item:
            raise NotFoundError("Cart item", item_id)

        variant = self.db.query(ProductVariant).filter(
            ProductVariant.id == item.variant_id
        ).first()
        if variant and variant.available_quantity < quantity:
            raise InsufficientStockError(
                variant_id=item.variant_id,
                available=variant.available_quantity,
                requested=quantity,
            )

        item.quantity = quantity
        self.db.commit()
        return self.get_cart(profile)

    def remove_item(self, profile: Profile, item_id: str) -> CartResponse:
        """Remove a specific cart item."""
        cart = self._get_or_create_cart(profile)
        item = (
            self.db.query(CartItem)
            .filter(CartItem.id == item_id, CartItem.cart_id == cart.id)
            .first()
        )
        if item:
            self.db.delete(item)
            self.db.commit()
        return self.get_cart(profile)

    def clear_cart(self, profile: Profile) -> CartResponse:
        """Remove all items from the cart."""
        cart = self._get_or_create_cart(profile)
        self.db.query(CartItem).filter(CartItem.cart_id == cart.id).delete()
        self.db.commit()
        return self.get_cart(profile)

    def validate_cart_for_checkout(self, profile: Profile) -> dict:
        """
        Validate all cart items before checkout.
        Returns: {"valid": bool, "items": [...], "errors": [...]}

        This is the critical server-side validation that prevents:
        - Purchasing out-of-stock items
        - Price manipulation
        - Purchasing unavailable products
        """
        cart = self._get_or_create_cart(profile)
        items = self.db.query(CartItem).filter(CartItem.cart_id == cart.id).all()

        if not items:
            return {"valid": False, "items": [], "errors": ["Cart is empty"]}

        validated_items = []
        errors = []

        for item in items:
            product = self.db.query(Product).filter(
                Product.id == item.product_id, Product.status == "published"
            ).first()

            variant = self.db.query(ProductVariant).filter(
                ProductVariant.id == item.variant_id, ProductVariant.is_active
            ).first()

            if not product:
                errors.append(f"Product '{item.product_id}' is no longer available")
                continue

            if not variant:
                errors.append("Selected variant is no longer available")
                continue

            if variant.available_quantity < item.quantity:
                errors.append(
                    f"{product.name} ({variant.size}/{variant.color}): "
                    f"only {variant.available_quantity} available"
                )
                continue

            # Price from DB — never from frontend
            unit_price = variant.price
            validated_items.append({
                "cart_item_id": item.id,
                "product_id": item.product_id,
                "variant_id": item.variant_id,
                "product_name": product.name,
                "sku": variant.sku,
                "size": variant.size,
                "color": variant.color,
                "quantity": item.quantity,
                "unit_price": unit_price,
                "total_price": unit_price * item.quantity,
            })

        subtotal = sum(i["total_price"] for i in validated_items)

        return {
            "valid": len(errors) == 0 and len(validated_items) > 0,
            "items": validated_items,
            "subtotal": subtotal,
            "errors": errors,
        }


class WishlistService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def _get_or_create_wishlist(self, profile: Profile) -> Wishlist:
        wishlist = self.db.query(Wishlist).filter(
            Wishlist.profile_id == profile.id
        ).first()
        if not wishlist:
            wishlist = Wishlist(id=str(uuid.uuid4()), profile_id=profile.id)
            self.db.add(wishlist)
            self.db.flush()
        return wishlist

    def get_wishlist(self, profile: Profile) -> list[WishlistItemResponse]:
        wishlist = self._get_or_create_wishlist(profile)
        items = self.db.query(WishlistItem).filter(
            WishlistItem.wishlist_id == wishlist.id
        ).all()

        results = []
        for item in items:
            product = self.db.query(Product).filter(Product.id == item.product_id).first()
            if not product:
                continue
            primary_image = next(
                (img.url for img in product.images if img.is_primary),
                next((img.url for img in product.images), None),
            )
            has_stock = any(
                v.available_quantity > 0 for v in product.variants if v.is_active
            )
            results.append(WishlistItemResponse(
                id=item.id,
                product_id=product.id,
                product_name=product.name,
                product_slug=product.slug,
                product_image=primary_image,
                price=product.price,
                compare_at_price=product.compare_at_price,
                available=product.status == "published" and has_stock,
            ))

        return results

    def add_product(self, profile: Profile, product_id: str) -> list[WishlistItemResponse]:
        """Add a product to the wishlist (idempotent)."""
        product = self.db.query(Product).filter(Product.id == product_id).first()
        if not product:
            raise NotFoundError("Product", product_id)

        wishlist = self._get_or_create_wishlist(profile)

        existing = (
            self.db.query(WishlistItem)
            .filter(
                WishlistItem.wishlist_id == wishlist.id,
                WishlistItem.product_id == product_id,
            )
            .first()
        )
        if not existing:
            wish_item = WishlistItem(
                id=str(uuid.uuid4()),
                wishlist_id=wishlist.id,
                product_id=product_id,
            )
            self.db.add(wish_item)
            self.db.commit()

        return self.get_wishlist(profile)

    def remove_product(self, profile: Profile, product_id: str) -> list[WishlistItemResponse]:
        wishlist = self._get_or_create_wishlist(profile)
        item = (
            self.db.query(WishlistItem)
            .filter(
                WishlistItem.wishlist_id == wishlist.id,
                WishlistItem.product_id == product_id,
            )
            .first()
        )
        if item:
            self.db.delete(item)
            self.db.commit()
        return self.get_wishlist(profile)
