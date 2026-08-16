"""
Order service — retrieval, status transitions, refunds.
Payment state flows from verified webhooks only.
"""

from __future__ import annotations

import uuid
from decimal import Decimal

from sqlalchemy.orm import Session, joinedload

from app.core.exceptions import NotFoundError, OrderError, PaymentError, PermissionDeniedError
from app.core.logging import get_logger
from app.models.auth import Profile
from app.models.order import Order, OrderItem, Payment, Shipment
from app.models.product import ProductVariant
from app.repositories.product import VariantRepository
from app.services.audit import AuditService

logger = get_logger(__name__)


class OrderService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.audit = AuditService(db)

    # ===========================
    # Customer: order access
    # ===========================

    def get_customer_order(self, order_id: str, profile: Profile) -> Order:
        """
        Get an order for the authenticated customer.
        IDOR protection: enforces profile_id match.
        """
        order = (
            self.db.query(Order)
            .options(joinedload(Order.items), joinedload(Order.shipments))
            .filter(Order.id == order_id)
            .first()
        )
        if not order:
            raise NotFoundError("Order", order_id)
        if order.profile_id != profile.id:
            raise PermissionDeniedError("You do not have access to this order")
        return order

    def list_customer_orders(
        self, profile: Profile, page: int = 1, limit: int = 20
    ) -> tuple[list[Order], int]:
        q = (
            self.db.query(Order)
            .filter(Order.profile_id == profile.id)
            .order_by(Order.created_at.desc())
        )
        total = q.count()
        orders = q.offset((page - 1) * limit).limit(limit).all()
        return orders, total

    def cancel_order(self, order_id: str, profile: Profile) -> Order:
        """
        Customer cancellation — only allowed while pending/confirmed.
        Releases reserved inventory.
        """
        order = self.get_customer_order(order_id, profile)

        if order.status not in ("pending", "confirmed"):
            raise OrderError(
                f"Cannot cancel an order with status '{order.status}'",
                "ORDER_CANNOT_CANCEL",
            )

        order.status = "cancelled"

        # Release reserved inventory
        for item in order.items:
            if item.variant_id:
                self._release_inventory(item.variant_id, item.quantity)

        self.db.commit()
        logger.info(f"Order {order.order_number} cancelled by customer {profile.id}")
        return order

    def create_return_request(
        self,
        order_id: str,
        profile: Profile,
        reason: str,
        items: list[dict],
    ) -> dict:
        """Create a return request for a delivered order."""
        from app.models.commerce import Return, ReturnEvent, ReturnItem

        order = self.get_customer_order(order_id, profile)

        if order.status not in ("delivered",):
            raise OrderError(
                "Returns can only be requested for delivered orders",
                "ORDER_NOT_RETURNABLE",
            )

        return_request = Return(
            id=str(uuid.uuid4()),
            order_id=order.id,
            profile_id=profile.id,
            status="requested",
            reason=reason,
        )
        self.db.add(return_request)
        self.db.flush()

        for item_data in items:
            order_item = (
                self.db.query(OrderItem)
                .filter(
                    OrderItem.id == item_data["order_item_id"],
                    OrderItem.order_id == order.id,
                )
                .first()
            )
            if not order_item:
                continue
            return_item = ReturnItem(
                id=str(uuid.uuid4()),
                return_id=return_request.id,
                order_item_id=order_item.id,
                quantity=item_data.get("quantity", order_item.quantity),
                reason=item_data.get("reason"),
            )
            self.db.add(return_item)

        event = ReturnEvent(
            id=str(uuid.uuid4()),
            return_id=return_request.id,
            status="requested",
            notes="Return requested by customer",
            performed_by=profile.id,
        )
        self.db.add(event)

        order.status = "returned"
        self.db.commit()

        return {"return_id": return_request.id, "status": "requested"}

    # ===========================
    # Admin: order management
    # ===========================

    def list_all_orders(
        self,
        page: int = 1,
        limit: int = 24,
        status: str | None = None,
        search: str | None = None,
    ) -> tuple[list[Order], int]:
        q = self.db.query(Order)
        if status:
            q = q.filter(Order.status == status)
        if search:
            like = f"%{search}%"
            q = q.filter(Order.order_number.ilike(like))
        total = q.count()
        orders = (
            q.order_by(Order.created_at.desc())
            .offset((page - 1) * limit)
            .limit(limit)
            .all()
        )
        return orders, total

    def admin_get_order(self, order_id: str) -> Order:
        order = (
            self.db.query(Order)
            .options(joinedload(Order.items), joinedload(Order.shipments))
            .filter(Order.id == order_id)
            .first()
        )
        if not order:
            raise NotFoundError("Order", order_id)
        return order

    def update_order_status(
        self, order_id: str, new_status: str, actor: Profile, notes: str | None = None
    ) -> Order:
        valid_statuses = {
            "pending", "confirmed", "processing", "shipped",
            "delivered", "cancelled", "returned", "refunded",
        }
        if new_status not in valid_statuses:
            raise OrderError(f"Invalid status '{new_status}'", "INVALID_STATUS")

        order = self.admin_get_order(order_id)
        old_status = order.status
        order.status = new_status

        if new_status == "cancelled" and old_status not in ("cancelled", "refunded"):
            for item in order.items:
                if item.variant_id:
                    self._release_inventory(item.variant_id, item.quantity)

        self.audit.log_action(
            "order_status_changed",
            "order",
            actor,
            order_id,
            details={"from": old_status, "to": new_status, "notes": notes},
        )
        self.db.commit()
        return order

    def create_refund(
        self, order_id: str, amount: Decimal, actor: Profile, reason: str | None = None
    ) -> dict:
        """
        Process a refund via Stripe.
        Only refunds up to the amount actually paid.
        """
        order = self.admin_get_order(order_id)
        payment = (
            self.db.query(Payment)
            .filter(Payment.order_id == order_id, Payment.status == "succeeded")
            .first()
        )
        if not payment:
            raise PaymentError("No successful payment found for this order")

        max_refund = payment.amount - payment.refunded_amount
        if amount > max_refund:
            raise PaymentError(
                f"Refund amount ${amount} exceeds refundable amount ${max_refund}",
                "REFUND_EXCEEDS_AMOUNT",
            )

        # Stripe refund
        refund_id = self._process_stripe_refund(payment, amount)

        payment.refunded_amount += amount
        if payment.refunded_amount >= payment.amount:
            payment.status = "refunded"
            order.payment_status = "refunded"
            order.status = "refunded"
        else:
            payment.status = "partially_refunded"
            order.payment_status = "partially_refunded"

        self.audit.log_action(
            "refund_created",
            "order",
            actor,
            order_id,
            details={"amount": str(amount), "reason": reason, "stripe_refund_id": refund_id},
        )
        self.db.commit()

        return {
            "refund_id": refund_id,
            "amount": float(amount),
            "status": payment.status,
        }

    def create_shipment(
        self, order_id: str, data: dict, actor: Profile
    ) -> Shipment:
        order = self.admin_get_order(order_id)

        shipment = Shipment(
            id=str(uuid.uuid4()),
            order_id=order_id,
            status="shipped",
            carrier=data.get("carrier"),
            tracking_number=data.get("tracking_number"),
            tracking_url=data.get("tracking_url"),
            estimated_delivery=data.get("estimated_delivery"),
            notes=data.get("notes"),
        )
        self.db.add(shipment)

        order.status = "shipped"
        if data.get("tracking_number"):
            # Would trigger shipping notification in Phase 11
            pass

        self.audit.log_action(
            "order_shipped",
            "order",
            actor,
            order_id,
            details={"tracking": data.get("tracking_number")},
        )
        self.db.commit()
        return shipment

    # ===========================
    # Helpers
    # ===========================

    def _release_inventory(self, variant_id: str, quantity: int) -> None:
        """Release reserved inventory when order is cancelled."""
        from sqlalchemy import text
        self.db.execute(
            text(
                "UPDATE product_variants "
                "SET reserved_quantity = CASE WHEN reserved_quantity > :qty "
                "    THEN reserved_quantity - :qty ELSE 0 END "
                "WHERE id = :id"
            ),
            {"qty": quantity, "id": variant_id},
        )

    def _process_stripe_refund(self, payment: Payment, amount: Decimal) -> str | None:
        from app.core.config import settings
        if not settings.stripe_secret_key or not payment.provider_payment_id:
            logger.warning("Stripe not configured — skipping refund")
            return None

        try:
            import stripe
            stripe.api_key = settings.stripe_secret_key
            refund = stripe.Refund.create(
                payment_intent=payment.provider_payment_id,
                amount=int(amount * 100),
            )
            return refund.id
        except Exception as e:
            logger.error(f"Stripe refund failed: {e}")
            raise PaymentError(f"Refund processing failed: {str(e)}")

    def serialize_order(self, order: Order) -> dict:
        """Build the full order response dict."""
        return {
            "id": order.id,
            "order_number": order.order_number,
            "status": order.status,
            "payment_status": order.payment_status,
            "items": [
                {
                    "id": item.id,
                    "product_name": item.product_name,
                    "product_sku": item.product_sku,
                    "size": item.size,
                    "color": item.color,
                    "quantity": item.quantity,
                    "unit_price": float(item.unit_price),
                    "total_price": float(item.total_price),
                    "image_url": item.image_url,
                }
                for item in order.items
            ],
            "subtotal": float(order.subtotal),
            "shipping_amount": float(order.shipping_amount),
            "tax_amount": float(order.tax_amount),
            "discount_amount": float(order.discount_amount),
            "total_amount": float(order.total_amount),
            "coupon_code": order.coupon_code,
            "shipping_address": {
                "full_name": order.shipping_full_name,
                "address_line_1": order.shipping_address_line_1,
                "address_line_2": order.shipping_address_line_2,
                "city": order.shipping_city,
                "state": order.shipping_state,
                "postal_code": order.shipping_postal_code,
                "country": order.shipping_country,
                "phone": order.shipping_phone,
            },
            "billing_address": {
                "full_name": order.billing_full_name,
                "address_line_1": order.billing_address_line_1,
                "address_line_2": order.billing_address_line_2,
                "city": order.billing_city,
                "state": order.billing_state,
                "postal_code": order.billing_postal_code,
                "country": order.billing_country,
                "phone": None,
            },
            "shipments": [
                {
                    "id": s.id,
                    "status": s.status,
                    "carrier": s.carrier,
                    "tracking_number": s.tracking_number,
                    "tracking_url": s.tracking_url,
                    "estimated_delivery": s.estimated_delivery,
                }
                for s in order.shipments
            ],
            "tracking_number": next(
                (s.tracking_number for s in order.shipments if s.tracking_number), None
            ),
            "tracking_url": next(
                (s.tracking_url for s in order.shipments if s.tracking_url), None
            ),
            "notes": order.notes,
            "created_at": order.created_at.isoformat(),
            "updated_at": order.updated_at.isoformat(),
        }
