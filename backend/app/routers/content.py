"""
Reviews, Notifications, CMS, and Analytics router.

Reviews:        /api/v1/products/{id}/reviews
Notifications:  /api/v1/notifications
Content:        /api/v1/content/*
Analytics:      /api/v1/admin/analytics/*
"""

from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.exceptions import ConflictError, NotFoundError, ReviewError
from app.core.logging import get_logger
from app.core.responses import paginated_response, success_response
from app.dependencies.auth import CurrentUser, OptionalUser, require_permission
from app.models.auth import Profile
from app.models.cms import (
    AuditLog,
    Banner,
    FAQ,
    HomepageSection,
    Page,
    SizeGuide,
)
from app.models.commerce import Notification, Review
from app.models.order import Order, OrderItem
from app.models.product import Product

logger = get_logger(__name__)

router = APIRouter(tags=["content"])


# ===========================
# PUBLIC: Reviews
# ===========================

@router.get("/products/{product_id}/reviews")
async def list_product_reviews(
    product_id: str,
    page: int = 1,
    limit: int = 20,
    db: Session = Depends(get_db),
) -> dict:
    q = (
        db.query(Review)
        .filter(Review.product_id == product_id, Review.is_approved)
        .order_by(Review.created_at.desc())
    )
    total = q.count()
    reviews = q.offset((page - 1) * limit).limit(limit).all()
    items = [_serialize_review(r) for r in reviews]
    return paginated_response(items=items, total=total, page=page, limit=limit)


@router.post("/products/{product_id}/reviews")
async def create_review(
    product_id: str,
    rating: int,
    title: str | None = None,
    body: str | None = None,
    reviewer_name: str | None = None,
    current_user: CurrentUser = ...,
    db: Session = Depends(get_db),
) -> dict:
    """
    Submit a product review.
    Verified purchase: checks if customer purchased this product.
    One review per customer per product.
    """
    # Check if product exists
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise NotFoundError("Product", product_id)

    if not (1 <= rating <= 5):
        raise ReviewError("Rating must be between 1 and 5")

    # Check for duplicate review
    existing = (
        db.query(Review)
        .filter(Review.product_id == product_id, Review.profile_id == current_user.id)
        .first()
    )
    if existing:
        raise ConflictError("You have already reviewed this product", "REVIEW_EXISTS")

    # Check if verified purchase
    order_with_product = (
        db.query(Order)
        .join(OrderItem, OrderItem.order_id == Order.id)
        .filter(
            Order.profile_id == current_user.id,
            OrderItem.product_id == product_id,
            Order.payment_status == "succeeded",
        )
        .first()
    )
    is_verified = order_with_product is not None

    review = Review(
        id=str(uuid.uuid4()),
        product_id=product_id,
        profile_id=current_user.id,
        order_id=order_with_product.id if order_with_product else None,
        rating=rating,
        title=title,
        body=body,
        reviewer_name=reviewer_name or (current_user.full_name or current_user.email.split("@")[0]),
        is_verified_purchase=is_verified,
        is_approved=False,  # Pending moderation
    )
    db.add(review)
    db.commit()
    db.refresh(review)

    return success_response(
        data=_serialize_review(review),
        message="Review submitted — pending approval",
    )


@router.patch("/reviews/{review_id}")
async def update_review(
    review_id: str,
    rating: int | None = None,
    title: str | None = None,
    body: str | None = None,
    current_user: CurrentUser = ...,
    db: Session = Depends(get_db),
) -> dict:
    """Customer updates their own review (re-enters moderation queue)."""
    review = db.query(Review).filter(Review.id == review_id).first()
    if not review:
        raise NotFoundError("Review", review_id)
    if review.profile_id != current_user.id:
        from app.core.exceptions import PermissionDeniedError
        raise PermissionDeniedError("You can only edit your own reviews")

    if rating is not None:
        if not (1 <= rating <= 5):
            raise ReviewError("Rating must be between 1 and 5")
        review.rating = rating
    if title is not None:
        review.title = title
    if body is not None:
        review.body = body

    review.is_approved = False  # Re-enter moderation
    db.commit()
    db.refresh(review)
    return success_response(data=_serialize_review(review), message="Review updated")


@router.delete("/reviews/{review_id}")
async def delete_review(
    review_id: str,
    current_user: CurrentUser = ...,
    db: Session = Depends(get_db),
) -> dict:
    review = db.query(Review).filter(Review.id == review_id).first()
    if not review:
        raise NotFoundError("Review", review_id)
    if review.profile_id != current_user.id:
        from app.core.exceptions import PermissionDeniedError
        raise PermissionDeniedError("You can only delete your own reviews")
    db.delete(review)
    db.commit()
    return success_response(message="Review deleted")


# ===========================
# ADMIN: Reviews
# ===========================

@router.get("/admin/reviews")
async def admin_list_reviews(
    page: int = 1,
    limit: int = 24,
    approved: bool | None = None,
    product_id: str | None = None,
    current_user: Profile = Depends(require_permission("products.read")),
    db: Session = Depends(get_db),
) -> dict:
    q = db.query(Review)
    if approved is not None:
        q = q.filter(Review.is_approved == approved)
    if product_id:
        q = q.filter(Review.product_id == product_id)
    total = q.count()
    reviews = q.order_by(Review.created_at.desc()).offset((page - 1) * limit).limit(limit).all()
    return paginated_response(
        items=[_serialize_review(r) for r in reviews], total=total, page=page, limit=limit
    )


@router.patch("/admin/reviews/{review_id}")
async def admin_moderate_review(
    review_id: str,
    is_approved: bool,
    current_user: Profile = Depends(require_permission("products.update")),
    db: Session = Depends(get_db),
) -> dict:
    review = db.query(Review).filter(Review.id == review_id).first()
    if not review:
        raise NotFoundError("Review", review_id)
    review.is_approved = is_approved
    review.moderated_by = current_user.id
    db.commit()
    return success_response(
        data=_serialize_review(review),
        message="Review approved" if is_approved else "Review rejected",
    )


# ===========================
# PUBLIC: Content / CMS
# ===========================

@router.get("/content/homepage")
async def get_homepage_content(db: Session = Depends(get_db)) -> dict:
    """Return all active homepage sections ordered by position."""
    sections = (
        db.query(HomepageSection)
        .filter(HomepageSection.is_active)
        .order_by(HomepageSection.position)
        .all()
    )
    active_banner = (
        db.query(Banner)
        .filter(Banner.is_active)
        .order_by(Banner.position)
        .first()
    )
    return success_response(
        data={
            "sections": [_serialize_section(s) for s in sections],
            "announcement_bar": _serialize_banner(active_banner) if active_banner else None,
        }
    )


@router.get("/content/pages/{slug}")
async def get_page(slug: str, db: Session = Depends(get_db)) -> dict:
    page = (
        db.query(Page)
        .filter(Page.slug == slug, Page.is_published)
        .first()
    )
    if not page:
        raise NotFoundError("Page", slug)
    return success_response(data=_serialize_page(page))


@router.get("/content/faqs")
async def list_faqs(
    category: str | None = None,
    db: Session = Depends(get_db),
) -> dict:
    q = db.query(FAQ).filter(FAQ.is_active)
    if category:
        q = q.filter(FAQ.category == category)
    faqs = q.order_by(FAQ.position).all()
    return success_response(
        data=[{"id": f.id, "question": f.question, "answer": f.answer, "category": f.category}
              for f in faqs]
    )


@router.get("/content/size-guides/{slug}")
async def get_size_guide(slug: str, db: Session = Depends(get_db)) -> dict:
    guide = db.query(SizeGuide).filter(
        SizeGuide.slug == slug, SizeGuide.is_active
    ).first()
    if not guide:
        raise NotFoundError("Size guide", slug)
    return success_response(
        data={"id": guide.id, "name": guide.name, "slug": guide.slug, "content": guide.content}
    )


# ===========================
# ADMIN: Content
# ===========================

@router.get("/admin/content/pages")
async def admin_list_pages(
    page: int = 1,
    limit: int = 50,
    current_user: Profile = Depends(require_permission("content.read")),
    db: Session = Depends(get_db),
) -> dict:
    q = db.query(Page)
    total = q.count()
    pages = q.order_by(Page.updated_at.desc()).offset((page - 1) * limit).limit(limit).all()
    return paginated_response(
        items=[_serialize_page(p) for p in pages], total=total, page=page, limit=limit
    )


@router.post("/admin/content/pages")
async def admin_create_page(
    title: str,
    slug: str,
    content: str,
    is_published: bool = False,
    seo_title: str | None = None,
    seo_description: str | None = None,
    current_user: Profile = Depends(require_permission("content.write")),
    db: Session = Depends(get_db),
) -> dict:
    existing = db.query(Page).filter(Page.slug == slug).first()
    if existing:
        raise ConflictError(f"Slug '{slug}' already exists", "SLUG_CONFLICT")
    page = Page(
        id=str(uuid.uuid4()),
        title=title,
        slug=slug,
        content=content,
        is_published=is_published,
        seo_title=seo_title,
        seo_description=seo_description,
    )
    db.add(page)
    db.commit()
    db.refresh(page)
    return success_response(data=_serialize_page(page), message="Page created")


@router.patch("/admin/content/pages/{page_id}")
async def admin_update_page(
    page_id: str,
    title: str | None = None,
    content: str | None = None,
    is_published: bool | None = None,
    seo_title: str | None = None,
    seo_description: str | None = None,
    current_user: Profile = Depends(require_permission("content.write")),
    db: Session = Depends(get_db),
) -> dict:
    page = db.query(Page).filter(Page.id == page_id).first()
    if not page:
        raise NotFoundError("Page", page_id)
    if title is not None:
        page.title = title
    if content is not None:
        page.content = content
    if is_published is not None:
        page.is_published = is_published
    if seo_title is not None:
        page.seo_title = seo_title
    if seo_description is not None:
        page.seo_description = seo_description
    db.commit()
    return success_response(data=_serialize_page(page), message="Page updated")


@router.get("/admin/content/homepage")
async def admin_get_homepage(
    current_user: Profile = Depends(require_permission("content.read")),
    db: Session = Depends(get_db),
) -> dict:
    sections = db.query(HomepageSection).order_by(HomepageSection.position).all()
    return success_response(data=[_serialize_section(s) for s in sections])


@router.patch("/admin/content/homepage")
async def admin_update_homepage_section(
    section_id: str,
    title: str | None = None,
    subtitle: str | None = None,
    image_url: str | None = None,
    link_url: str | None = None,
    link_text: str | None = None,
    is_active: bool | None = None,
    position: int | None = None,
    current_user: Profile = Depends(require_permission("content.write")),
    db: Session = Depends(get_db),
) -> dict:
    section = db.query(HomepageSection).filter(HomepageSection.id == section_id).first()
    if not section:
        raise NotFoundError("Homepage section", section_id)

    for field, value in [
        ("title", title), ("subtitle", subtitle), ("image_url", image_url),
        ("link_url", link_url), ("link_text", link_text),
        ("is_active", is_active), ("position", position),
    ]:
        if value is not None:
            setattr(section, field, value)

    db.commit()
    return success_response(data=_serialize_section(section), message="Section updated")


# ===========================
# NOTIFICATIONS
# ===========================

@router.get("/notifications")
async def list_notifications(
    page: int = 1,
    limit: int = 20,
    current_user: CurrentUser = ...,
    db: Session = Depends(get_db),
) -> dict:
    q = (
        db.query(Notification)
        .filter(Notification.profile_id == current_user.id)
        .order_by(Notification.created_at.desc())
    )
    total = q.count()
    notifications = q.offset((page - 1) * limit).limit(limit).all()
    return paginated_response(
        items=[_serialize_notification(n) for n in notifications],
        total=total,
        page=page,
        limit=limit,
    )


@router.patch("/notifications/{notification_id}/read")
async def mark_notification_read(
    notification_id: str,
    current_user: CurrentUser = ...,
    db: Session = Depends(get_db),
) -> dict:
    n = db.query(Notification).filter(
        Notification.id == notification_id,
        Notification.profile_id == current_user.id,
    ).first()
    if not n:
        raise NotFoundError("Notification", notification_id)
    n.is_read = True
    db.commit()
    return success_response(message="Marked as read")


@router.post("/notifications/read-all")
async def mark_all_read(
    current_user: CurrentUser = ...,
    db: Session = Depends(get_db),
) -> dict:
    db.query(Notification).filter(
        Notification.profile_id == current_user.id,
        not Notification.is_read,
    ).update({"is_read": True})
    db.commit()
    return success_response(message="All notifications marked as read")


# ===========================
# ANALYTICS
# ===========================

class TrackEventRequest(BaseModel):
    event_type: str
    page_url: str | None = None
    product_id: str | None = None
    search_query: str | None = None
    metadata: dict | None = None


@router.post("/analytics/event")
async def track_event(
    body: TrackEventRequest,
    request: Request,
    db: Session = Depends(get_db),
) -> dict:
    """Track a storefront event. Anonymous events have no profile_id.
    Auth is optional — we check the token ourselves to avoid DB dependency issues."""
    from app.models.cms import AnalyticsEvent

    event_type = body.event_type
    page_url = body.page_url
    product_id = body.product_id
    search_query = body.search_query
    metadata = body.metadata

    # Resolve profile_id without requiring auth (graceful for anonymous)
    profile_id: str | None = None
    try:
        auth_header = request.headers.get("authorization", "")
        if auth_header.lower().startswith("bearer "):
            token = auth_header.split(" ", 1)[1]
            from app.core.jwt import verify_supabase_token
            token_data = await verify_supabase_token(token)
            if token_data:
                supabase_id = token_data.get("id")
                if supabase_id:
                    from app.models.auth import Profile as ProfileModel
                    profile = db.query(ProfileModel).filter(
                        ProfileModel.supabase_user_id == supabase_id
                    ).first()
                    if profile:
                        profile_id = profile.id
    except Exception:
        pass  # anonymous is fine

    allowed_events = {
        "page_view", "product_view", "search", "add_to_cart",
        "remove_from_cart", "wishlist_add", "checkout_started",
        "payment_started", "purchase", "review_submitted", "newsletter_signup",
    }
    if event_type not in allowed_events:
        return success_response(message="Event ignored")

    event = AnalyticsEvent(
        id=str(uuid.uuid4()),
        profile_id=profile_id,
        event_type=event_type,
        page_url=page_url,
        product_id=product_id,
        search_query=search_query,
        details=json.dumps(metadata) if metadata else None,
        ip_address=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent"),
    )
    db.add(event)
    db.commit()
    return success_response(message="Event tracked")


@router.get("/admin/analytics/overview")
async def analytics_overview(
    current_user: Profile = Depends(require_permission("analytics.read")),
    db: Session = Depends(get_db),
) -> dict:
    """Dashboard metrics overview."""
    from app.models.cms import AnalyticsEvent
    from app.models.auth import Profile as ProfileModel
    from decimal import Decimal
    from sqlalchemy import func

    total_revenue = (
        db.query(func.sum(Order.total_amount))
        .filter(Order.payment_status == "succeeded")
        .scalar()
        or Decimal("0")
    )
    total_orders = db.query(func.count(Order.id)).scalar() or 0
    total_customers = db.query(func.count(ProfileModel.id)).scalar() or 0
    total_products = (
        db.query(func.count(Product.id))
        .filter(Product.status == "published")
        .scalar()
        or 0
    )
    pending_orders = (
        db.query(func.count(Order.id))
        .filter(Order.status.in_(["pending", "confirmed", "processing"]))
        .scalar()
        or 0
    )

    from app.models.product import ProductVariant
    low_stock_count = (
        db.query(func.count(ProductVariant.id))
        .filter(
            ProductVariant.is_active,
            ProductVariant.stock_quantity - ProductVariant.reserved_quantity
            <= ProductVariant.low_stock_threshold,
            ProductVariant.stock_quantity - ProductVariant.reserved_quantity >= 0,
        )
        .scalar()
        or 0
    )

    avg_order_value = (
        float(total_revenue) / total_orders if total_orders > 0 else 0
    )

    return success_response(
        data={
            "revenue": float(total_revenue),
            "orders": total_orders,
            "customers": total_customers,
            "products": total_products,
            "pending_orders": pending_orders,
            "low_stock_variants": low_stock_count,
            "average_order_value": round(avg_order_value, 2),
        }
    )


@router.get("/admin/audit-logs")
async def list_audit_logs(
    page: int = 1,
    limit: int = 50,
    action: str | None = None,
    resource: str | None = None,
    current_user: Profile = Depends(require_permission("analytics.read")),
    db: Session = Depends(get_db),
) -> dict:
    from app.services.audit import AuditService

    service = AuditService(db)
    logs, total = service.list_logs(
        page=page, limit=limit, action=action, resource=resource
    )
    items = [
        {
            "id": log.id,
            "actor_id": log.actor_id,
            "actor_email": log.actor_email,
            "action": log.action,
            "resource": log.resource,
            "resource_id": log.resource_id,
            "details": json.loads(log.details) if log.details else None,
            "ip_address": log.ip_address,
            "created_at": log.created_at.isoformat(),
        }
        for log in logs
    ]
    return paginated_response(items=items, total=total, page=page, limit=limit)


# ===========================
# Serializers
# ===========================

def _serialize_review(r: Review) -> dict:
    return {
        "id": r.id,
        "product_id": r.product_id,
        "rating": r.rating,
        "title": r.title,
        "body": r.body,
        "reviewer_name": r.reviewer_name,
        "is_verified_purchase": r.is_verified_purchase,
        "is_approved": r.is_approved,
        "created_at": r.created_at.isoformat(),
    }


def _serialize_section(s: HomepageSection) -> dict:
    return {
        "id": s.id,
        "type": s.type,
        "title": s.title,
        "subtitle": s.subtitle,
        "image_url": s.image_url,
        "mobile_image_url": s.mobile_image_url,
        "link_url": s.link_url,
        "link_text": s.link_text,
        "collection_id": s.collection_id,
        "position": s.position,
        "is_active": s.is_active,
        "data": json.loads(s.data) if s.data else None,
    }


def _serialize_page(p: Page) -> dict:
    return {
        "id": p.id,
        "title": p.title,
        "slug": p.slug,
        "content": p.content,
        "is_published": p.is_published,
        "seo_title": p.seo_title,
        "seo_description": p.seo_description,
        "updated_at": p.updated_at.isoformat(),
    }


def _serialize_banner(b: Banner) -> dict:
    return {
        "id": b.id,
        "title": b.title,
        "message": b.message,
        "link_url": b.link_url,
        "link_text": b.link_text,
        "background_color": b.background_color,
        "text_color": b.text_color,
    }


def _serialize_notification(n: Notification) -> dict:
    return {
        "id": n.id,
        "type": n.type,
        "title": n.title,
        "message": n.message,
        "is_read": n.is_read,
        "data": json.loads(n.data) if n.data else None,
        "created_at": n.created_at.isoformat(),
    }
