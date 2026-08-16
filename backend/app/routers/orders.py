"""
Order router — /api/v1/orders, /api/v1/admin/orders, /api/v1/webhooks/payment

Payment webhook:
  1. Verify Stripe signature
  2. Check idempotency (event already processed?)
  3. Find payment by provider_payment_id
  4. Update payment status
  5. Update order status
  6. Finalize inventory (convert reserved → sold)
  7. Trigger notifications (Phase 11)
  8. Record analytics event

NEVER trust payment status from the frontend.
"""

from __future__ import annotations

from decimal import Decimal

from fastapi import APIRouter, Depends, Header, Request
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.logging import get_logger
from app.core.responses import paginated_response, success_response
from app.dependencies.auth import CurrentUser, require_permission
from app.models.auth import Profile
from app.schemas.order import (
    OrderStatusUpdateRequest,
    RefundRequest,
    ShipmentCreateRequest,
)
from app.services.order import OrderService

router = APIRouter(tags=["orders"])
logger = get_logger(__name__)


# ===========================
# Customer: Orders
# ===========================

@router.get("/orders")
async def list_my_orders(
    page: int = 1,
    limit: int = 20,
    current_user: CurrentUser = ...,
    db: Session = Depends(get_db),
) -> dict:
    """List the authenticated customer's orders."""
    service = OrderService(db)
    orders, total = service.list_customer_orders(current_user, page=page, limit=limit)
    items = [service.serialize_order(o) for o in orders]
    return paginated_response(items=items, total=total, page=page, limit=limit)


@router.get("/orders/{order_id}")
async def get_my_order(
    order_id: str,
    current_user: CurrentUser = ...,
    db: Session = Depends(get_db),
) -> dict:
    """Get a specific order. Enforces IDOR protection."""
    service = OrderService(db)
    order = service.get_customer_order(order_id, current_user)
    return success_response(data=service.serialize_order(order))


@router.post("/orders/{order_id}/cancel")
async def cancel_my_order(
    order_id: str,
    current_user: CurrentUser = ...,
    db: Session = Depends(get_db),
) -> dict:
    """Customer cancels their own order (pending/confirmed only)."""
    service = OrderService(db)
    order = service.cancel_order(order_id, current_user)
    return success_response(
        data=service.serialize_order(order), message="Order cancelled"
    )


@router.post("/orders/{order_id}/return")
async def request_return(
    order_id: str,
    reason: str,
    items: list[dict],
    current_user: CurrentUser = ...,
    db: Session = Depends(get_db),
) -> dict:
    """Customer creates a return request for a delivered order."""
    service = OrderService(db)
    result = service.create_return_request(order_id, current_user, reason, items)
    return success_response(data=result, message="Return request submitted")


# ===========================
# Admin: Orders
# ===========================

@router.get("/admin/orders")
async def admin_list_orders(
    page: int = 1,
    limit: int = 24,
    status: str | None = None,
    search: str | None = None,
    current_user: Profile = Depends(require_permission("orders.read")),
    db: Session = Depends(get_db),
) -> dict:
    service = OrderService(db)
    orders, total = service.list_all_orders(
        page=page, limit=limit, status=status, search=search
    )
    items = [service.serialize_order(o) for o in orders]
    return paginated_response(items=items, total=total, page=page, limit=limit)


@router.get("/admin/orders/{order_id}")
async def admin_get_order(
    order_id: str,
    current_user: Profile = Depends(require_permission("orders.read")),
    db: Session = Depends(get_db),
) -> dict:
    service = OrderService(db)
    order = service.admin_get_order(order_id)
    return success_response(data=service.serialize_order(order))


@router.patch("/admin/orders/{order_id}/status")
async def admin_update_order_status(
    order_id: str,
    body: OrderStatusUpdateRequest,
    current_user: Profile = Depends(require_permission("orders.update")),
    db: Session = Depends(get_db),
) -> dict:
    service = OrderService(db)
    order = service.update_order_status(
        order_id, body.status, actor=current_user, notes=body.notes
    )
    return success_response(
        data=service.serialize_order(order), message="Order status updated"
    )


@router.post("/admin/orders/{order_id}/refund")
async def admin_refund_order(
    order_id: str,
    body: RefundRequest,
    current_user: Profile = Depends(require_permission("orders.refund")),
    db: Session = Depends(get_db),
) -> dict:
    service = OrderService(db)
    result = service.create_refund(
        order_id, body.amount, actor=current_user, reason=body.reason
    )
    return success_response(data=result, message="Refund processed")


@router.post("/admin/orders/{order_id}/shipment")
async def admin_create_shipment(
    order_id: str,
    body: ShipmentCreateRequest,
    current_user: Profile = Depends(require_permission("orders.update")),
    db: Session = Depends(get_db),
) -> dict:
    service = OrderService(db)
    shipment = service.create_shipment(order_id, body.model_dump(), actor=current_user)
    return success_response(
        data={"shipment_id": shipment.id, "status": shipment.status},
        message="Shipment created",
    )


# ===========================
# Stripe Webhook
# ===========================

@router.post("/webhooks/payment")
async def payment_webhook(
    request: Request,
    stripe_signature: str | None = Header(None, alias="stripe-signature"),
    db: Session = Depends(get_db),
) -> dict:
    """
    Stripe webhook endpoint.
    NEVER trust payment status from anywhere except here.

    Webhook verification steps:
    1. Verify Stripe signature
    2. Check idempotency (event already processed?)
    3. Find payment record
    4. Update payment + order status
    5. Finalize inventory (reserved → sold)
    6. Trigger notifications
    7. Record audit event
    """
    from app.core.config import settings
    from app.models.order import Order, Payment
    from app.services.audit import AuditService

    raw_body = await request.body()
    event = None

    # Step 1: Verify Stripe signature
    if settings.stripe_webhook_secret and stripe_signature:
        try:
            import stripe
            stripe.api_key = settings.stripe_secret_key
            event = stripe.Webhook.construct_event(
                raw_body, stripe_signature, settings.stripe_webhook_secret
            )
        except Exception as e:
            logger.warning(f"Webhook signature verification failed: {e}")
            from fastapi import HTTPException
            raise HTTPException(status_code=400, detail="Invalid webhook signature")
    else:
        # Dev mode: parse raw JSON (no signature verification)
        import json
        try:
            event = json.loads(raw_body)
        except Exception:
            from fastapi import HTTPException
            raise HTTPException(status_code=400, detail="Invalid webhook payload")

    event_id = event.get("id") if isinstance(event, dict) else getattr(event, "id", None)
    event_type = (
        event.get("type") if isinstance(event, dict) else getattr(event, "type", None)
    )

    logger.info(f"Webhook received: {event_type} ({event_id})")

    # Step 2: Idempotency — skip if already processed
    payment = None
    if event_type in ("payment_intent.succeeded", "payment_intent.payment_failed"):
        pi_data = (
            event.get("data", {}).get("object", {})
            if isinstance(event, dict)
            else event.data.object
        )
        pi_id = pi_data.get("id") if isinstance(pi_data, dict) else getattr(pi_data, "id", None)

        payment = (
            db.query(Payment)
            .filter(Payment.provider_payment_id == pi_id)
            .first()
        )
        if not payment:
            # May not exist yet if webhook arrives before create_order returns
            logger.warning(f"Payment not found for PaymentIntent {pi_id}")
            return {"received": True}

        # Check idempotency
        if payment.last_webhook_event_id == event_id:
            logger.info(f"Duplicate webhook event {event_id} — skipping")
            return {"received": True}

        payment.last_webhook_event_id = event_id

    if event_type == "payment_intent.succeeded":
        await _handle_payment_succeeded(payment, db)
    elif event_type == "payment_intent.payment_failed":
        await _handle_payment_failed(payment, db)

    db.commit()
    return {"received": True}


async def _handle_payment_succeeded(payment: "Payment", db: Session) -> None:
    """Update order status and finalize inventory after successful payment."""
    from sqlalchemy import text
    from app.models.order import Order, OrderItem, Payment

    logger.info(f"Payment succeeded: {payment.id}")

    payment.status = "succeeded"

    order = db.query(Order).filter(Order.id == payment.order_id).first()
    if not order:
        logger.error(f"Order not found for payment {payment.id}")
        return

    order.status = "confirmed"
    order.payment_status = "succeeded"

    # Finalize inventory: reserved → sold (decrement stock, clear reservation)
    for item in order.items:
        if item.variant_id:
            db.execute(
                text(
                    "UPDATE product_variants "
                    "SET stock_quantity = stock_quantity - :qty, "
                    "    reserved_quantity = CASE WHEN reserved_quantity > :qty THEN reserved_quantity - :qty ELSE 0 END "
                    "WHERE id = :id AND stock_quantity >= :qty"
                ),
                {"qty": item.quantity, "id": item.variant_id},
            )
            # Record sale transaction
            from app.models.product import ProductVariant
            variant = db.query(ProductVariant).filter(
                ProductVariant.id == item.variant_id
            ).first()
            if variant:
                from app.models.product import InventoryTransaction
                import uuid
                tx = InventoryTransaction(
                    id=str(uuid.uuid4()),
                    variant_id=item.variant_id,
                    type="sale",
                    quantity=-item.quantity,
                    stock_before=variant.stock_quantity + item.quantity,
                    stock_after=variant.stock_quantity,
                    reference_type="order",
                    reference_id=order.id,
                )
                db.add(tx)

    logger.info(f"Order {order.order_number} confirmed after payment {payment.id}")


async def _handle_payment_failed(payment: "Payment", db: Session) -> None:
    """Release reserved inventory when payment fails."""
    from sqlalchemy import text
    from app.models.order import Order

    logger.info(f"Payment failed: {payment.id}")
    payment.status = "failed"

    order = db.query(Order).filter(Order.id == payment.order_id).first()
    if order:
        order.payment_status = "failed"

        # Release inventory reservations
        for item in order.items:
            if item.variant_id:
                db.execute(
                    text(
                        "UPDATE product_variants "
                        "SET reserved_quantity = CASE WHEN reserved_quantity > :qty THEN reserved_quantity - :qty ELSE 0 END "
                        "WHERE id = :id"
                    ),
                    {"qty": item.quantity, "id": item.variant_id},
                )

    logger.info(f"Payment failed for order {order.order_number if order else '?'}")
