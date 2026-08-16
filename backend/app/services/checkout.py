"""
Checkout service.

Flow:
  1. Validate cart items (product, variant, price, stock)
  2. Validate coupon (if provided)
  3. Calculate shipping
  4. Calculate tax
  5. Reserve inventory (with row-level locking)
  6. Create order (snapshot product data)
  7. Create payment intent via payment provider
  8. Return client_secret for frontend to complete payment

Payment state is ONLY updated from verified webhooks — never here.
"""

from __future__ import annotations

import uuid
from decimal import Decimal, ROUND_HALF_UP

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.core.exceptions import (
    CartError,
    CheckoutError,
    CouponError,
    InsufficientStockError,
    NotFoundError,
    PaymentError,
)
from app.core.logging import get_logger
from app.models.auth import Profile
from app.models.cart import Cart, CartItem
from app.models.commerce import Coupon, CouponUsage
from app.models.order import Order, OrderItem, Payment, ShippingRate, ShippingZone
from app.models.product import Product, ProductVariant
from app.repositories.product import VariantRepository
from app.schemas.order import CheckoutRequest
from app.services.cart import CartService

logger = get_logger(__name__)

_money = Decimal("0.01")


def _round(amount: Decimal) -> Decimal:
    return amount.quantize(_money, rounding=ROUND_HALF_UP)


class CheckoutService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.cart_service = CartService(db)
        self.variant_repo = VariantRepository(db)

    def create_order(self, profile: Profile, request: CheckoutRequest) -> dict:
        """
        Validate, reserve inventory, create order, create payment intent.
        Uses idempotency key to prevent duplicate orders.

        Returns: {"order_id", "payment_id", "client_secret", "total_amount"}
        """
        # Check idempotency
        existing_payment = (
            self.db.query(Payment)
            .filter(Payment.idempotency_key == request.idempotency_key)
            .first()
        )
        if existing_payment:
            order = self.db.query(Order).filter(
                Order.id == existing_payment.order_id
            ).first()
            return {
                "order_id": existing_payment.order_id,
                "payment_id": existing_payment.id,
                "client_secret": existing_payment.provider_client_secret,
                "total_amount": existing_payment.amount,
                "already_exists": True,
            }

        # Step 1: Validate cart
        cart_validation = self.cart_service.validate_cart_for_checkout(profile)
        if not cart_validation["valid"]:
            raise CheckoutError(
                "Cart validation failed",
                "CART_INVALID",
                details=cart_validation["errors"],
            )

        validated_items = cart_validation["items"]
        subtotal = cart_validation["subtotal"]

        # Step 2: Validate coupon (if provided)
        discount_amount = Decimal("0.00")
        coupon = None
        if request.coupon_code:
            coupon, discount_amount = self._validate_coupon(
                request.coupon_code, profile, subtotal
            )

        # Step 3: Calculate shipping
        shipping_amount = self._calculate_shipping(
            request.shipping_address.country,
            request.shipping_method_id,
            subtotal,
        )

        # Step 4: Calculate tax
        tax_amount = self._calculate_tax(
            request.shipping_address.country,
            request.shipping_address.state,
            subtotal - discount_amount,
        )

        # Step 5: Total
        total_amount = _round(subtotal + shipping_amount + tax_amount - discount_amount)

        # Step 6: Reserve inventory (row-level locks)
        try:
            for item in validated_items:
                self._reserve_stock(item["variant_id"], item["quantity"])
        except InsufficientStockError:
            self.db.rollback()
            raise

        # Step 7: Create order
        billing_address = request.billing_address or request.shipping_address
        order = self._create_order(
            profile=profile,
            validated_items=validated_items,
            shipping_address=request.shipping_address,
            billing_address=billing_address,
            subtotal=subtotal,
            shipping_amount=shipping_amount,
            tax_amount=tax_amount,
            discount_amount=discount_amount,
            total_amount=total_amount,
            coupon_code=request.coupon_code,
        )

        # Step 8: Record coupon usage (committed with the order)
        if coupon and discount_amount > 0:
            self._record_coupon_usage(coupon, profile, order, discount_amount)
            coupon.usage_count += 1

        # Step 9: Create payment record (provider integration in Phase 7)
        payment = Payment(
            id=str(uuid.uuid4()),
            order_id=order.id,
            provider="stripe",
            status="pending",
            amount=total_amount,
            currency="USD",
            idempotency_key=request.idempotency_key,
        )
        self.db.add(payment)

        # Clear cart
        cart = self.db.query(Cart).filter(Cart.profile_id == profile.id).first()
        if cart:
            self.db.query(CartItem).filter(CartItem.cart_id == cart.id).delete()

        self.db.commit()
        self.db.refresh(order)
        self.db.refresh(payment)

        # Step 10: Create Stripe PaymentIntent (requires Stripe credentials)
        client_secret = self._create_stripe_payment_intent(payment, total_amount)
        if client_secret:
            payment.provider_client_secret = client_secret
            self.db.commit()

        logger.info(
            f"Order {order.order_number} created for {profile.email}, "
            f"total: {total_amount}"
        )

        return {
            "order_id": order.id,
            "order_number": order.order_number,
            "payment_id": payment.id,
            "client_secret": client_secret,
            "total_amount": total_amount,
        }

    def _reserve_stock(self, variant_id: str, quantity: int) -> None:
        """
        Reserve stock for a variant.
        Uses SELECT FOR UPDATE on PostgreSQL to prevent overselling.
        Falls back gracefully for SQLite (tests).
        """
        from sqlalchemy import text
        from app.core.config import settings

        # PostgreSQL: use row-level locking
        use_for_update = "postgresql" in (settings.database_url or "").lower()
        lock_clause = "FOR UPDATE" if use_for_update else ""

        result = self.db.execute(
            text(
                f"SELECT id, stock_quantity, reserved_quantity "
                f"FROM product_variants WHERE id = :id {lock_clause}"
            ),
            {"id": variant_id},
        ).fetchone()

        if not result:
            raise NotFoundError("Product variant", variant_id)

        available = result.stock_quantity - result.reserved_quantity
        if available < quantity:
            raise InsufficientStockError(
                variant_id=variant_id,
                available=available,
                requested=quantity,
            )

        self.db.execute(
            text(
                "UPDATE product_variants "
                "SET reserved_quantity = reserved_quantity + :qty "
                "WHERE id = :id"
            ),
            {"qty": quantity, "id": variant_id},
        )

    def _create_order(
        self,
        profile: Profile,
        validated_items: list[dict],
        shipping_address,
        billing_address,
        subtotal: Decimal,
        shipping_amount: Decimal,
        tax_amount: Decimal,
        discount_amount: Decimal,
        total_amount: Decimal,
        coupon_code: str | None,
    ) -> Order:
        """Create the order and its line items with full data snapshots."""
        order_number = self._generate_order_number()

        order = Order(
            id=str(uuid.uuid4()),
            profile_id=profile.id,
            order_number=order_number,
            status="pending",
            payment_status="pending",
            subtotal=subtotal,
            shipping_amount=shipping_amount,
            tax_amount=tax_amount,
            discount_amount=discount_amount,
            total_amount=total_amount,
            coupon_code=coupon_code,
            # Shipping address snapshot
            shipping_full_name=shipping_address.full_name,
            shipping_address_line_1=shipping_address.address_line_1,
            shipping_address_line_2=shipping_address.address_line_2,
            shipping_city=shipping_address.city,
            shipping_state=shipping_address.state,
            shipping_postal_code=shipping_address.postal_code,
            shipping_country=shipping_address.country,
            shipping_phone=shipping_address.phone,
            # Billing address snapshot
            billing_full_name=billing_address.full_name,
            billing_address_line_1=billing_address.address_line_1,
            billing_address_line_2=billing_address.address_line_2,
            billing_city=billing_address.city,
            billing_state=billing_address.state,
            billing_postal_code=billing_address.postal_code,
            billing_country=billing_address.country,
        )
        self.db.add(order)
        self.db.flush()

        # Create order items — SNAPSHOT product data at purchase time
        for item in validated_items:
            product = self.db.query(Product).filter(Product.id == item["product_id"]).first()
            primary_image = None
            if product:
                primary_image = next(
                    (img.url for img in product.images if img.is_primary),
                    next((img.url for img in product.images), None),
                )

            order_item = OrderItem(
                id=str(uuid.uuid4()),
                order_id=order.id,
                product_id=item["product_id"],
                variant_id=item["variant_id"],
                product_name=item["product_name"],
                product_sku=item["sku"],
                size=item["size"],
                color=item["color"],
                quantity=item["quantity"],
                unit_price=item["unit_price"],
                total_price=item["total_price"],
                image_url=primary_image,
            )
            self.db.add(order_item)

        return order

    def _validate_coupon(
        self, code: str, profile: Profile, subtotal: Decimal
    ) -> tuple[Coupon, Decimal]:
        """Validate coupon and return (coupon, discount_amount)."""
        from datetime import datetime, timezone

        coupon = (
            self.db.query(Coupon)
            .filter(Coupon.code == code.upper(), Coupon.is_active)
            .first()
        )
        if not coupon:
            raise CouponError(f"Coupon '{code}' is not valid", "COUPON_NOT_FOUND")

        now = datetime.now(timezone.utc)
        if coupon.starts_at and coupon.starts_at > now:
            raise CouponError("Coupon is not yet active", "COUPON_NOT_ACTIVE")
        if coupon.expires_at and coupon.expires_at < now:
            raise CouponError("Coupon has expired", "COUPON_EXPIRED")

        if coupon.usage_limit and coupon.usage_count >= coupon.usage_limit:
            raise CouponError("Coupon usage limit reached", "COUPON_EXHAUSTED")

        if coupon.minimum_order_amount and subtotal < coupon.minimum_order_amount:
            raise CouponError(
                f"Minimum order of ${coupon.minimum_order_amount} required",
                "COUPON_MIN_ORDER",
            )

        # Per-customer limit
        if coupon.per_customer_limit:
            usage_count = (
                self.db.query(CouponUsage)
                .filter(
                    CouponUsage.coupon_id == coupon.id,
                    CouponUsage.profile_id == profile.id,
                )
                .count()
            )
            if usage_count >= coupon.per_customer_limit:
                raise CouponError("You've already used this coupon", "COUPON_ALREADY_USED")

        # Calculate discount
        discount = Decimal("0.00")
        if coupon.discount_type == "percentage":
            discount = _round(subtotal * coupon.discount_value / 100)
            if coupon.maximum_discount:
                discount = min(discount, coupon.maximum_discount)
        elif coupon.discount_type == "fixed":
            discount = min(coupon.discount_value, subtotal)
        # free_shipping handled in shipping calculation

        return coupon, discount

    def _calculate_shipping(
        self, country: str, method_id: str | None, subtotal: Decimal
    ) -> Decimal:
        """Calculate shipping rate based on country and method."""
        if not method_id:
            return Decimal("0.00")

        # Look up rate by method + zone matching country
        rate_row = (
            self.db.query(ShippingRate)
            .join(ShippingZone)
            .filter(
                ShippingRate.method_id == method_id,
                ShippingRate.is_active,
                ShippingZone.is_active,
                ShippingZone.countries.contains(country),
            )
            .first()
        )

        if not rate_row:
            return Decimal("0.00")

        if rate_row.free_above and subtotal >= rate_row.free_above:
            return Decimal("0.00")

        return rate_row.rate

    def _calculate_tax(self, country: str, state: str | None, taxable_amount: Decimal) -> Decimal:
        """Calculate tax from configured tax rates."""
        from app.models.cms import TaxRate

        query = self.db.query(TaxRate).filter(
            TaxRate.country == country, TaxRate.is_active
        )
        if state:
            # Prefer state-specific rate
            state_rate = query.filter(TaxRate.state == state).first()
            if state_rate:
                return _round(taxable_amount * Decimal(state_rate.rate))

        country_rate = query.filter(TaxRate.state.is_(None)).first()
        if country_rate:
            return _round(taxable_amount * Decimal(country_rate.rate))

        return Decimal("0.00")

    def _record_coupon_usage(
        self, coupon: Coupon, profile: Profile, order: Order, discount_amount: Decimal
    ) -> None:
        usage = CouponUsage(
            id=str(uuid.uuid4()),
            coupon_id=coupon.id,
            profile_id=profile.id,
            order_id=order.id,
            discount_amount=discount_amount,
        )
        self.db.add(usage)

    def _generate_order_number(self) -> str:
        """Generate a unique, human-readable order number."""
        import random
        import string
        timestamp = uuid.uuid1().time_low  # timestamp-based
        suffix = "".join(random.choices(string.ascii_uppercase + string.digits, k=4))
        return f"ORD-{timestamp:08X}-{suffix}"

    def _create_stripe_payment_intent(
        self, payment: Payment, amount: Decimal
    ) -> str | None:
        """
        Create a Stripe PaymentIntent and return the client_secret.
        Returns None if Stripe is not configured (dev mode).
        """
        from app.core.config import settings

        if not settings.stripe_secret_key:
            logger.warning("Stripe not configured — skipping PaymentIntent creation")
            return None

        try:
            import stripe
            stripe.api_key = settings.stripe_secret_key

            intent = stripe.PaymentIntent.create(
                amount=int(amount * 100),  # Stripe uses cents
                currency="usd",
                metadata={
                    "payment_id": payment.id,
                    "order_id": payment.order_id,
                },
                idempotency_key=payment.idempotency_key,
            )
            payment.provider_payment_id = intent.id
            return intent.client_secret

        except Exception as e:
            logger.error(f"Stripe PaymentIntent creation failed: {e}")
            raise PaymentError(f"Payment initialization failed: {str(e)}")
