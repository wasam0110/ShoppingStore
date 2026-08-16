"""
Tests for reviews, notifications, CMS content, and analytics endpoints.
"""

from __future__ import annotations

import uuid
from decimal import Decimal
from unittest.mock import AsyncMock, patch

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.auth import Permission, Profile, Role, RolePermission, UserRole
from app.models.commerce import Review
from app.models.order import Order, OrderItem
from app.models.product import Product, ProductVariant


# ===========================
# Helpers
# ===========================

def _roles(db: Session) -> None:
    for name in ("customer", "admin", "super_admin"):
        if not db.query(Role).filter(Role.name == name).first():
            db.add(Role(id=str(uuid.uuid4()), name=name, is_system=True))
    db.flush()


def _profile(db: Session, email: str = "user@test.com", role: str = "customer") -> Profile:
    _roles(db)
    p = Profile(
        id=str(uuid.uuid4()),
        supabase_user_id=str(uuid.uuid4()),
        email=email,
        full_name="Test User",
        is_active=True,
        email_verified=True,
    )
    db.add(p)
    db.flush()
    role_obj = db.query(Role).filter(Role.name == role).first()
    if role_obj:
        db.add(UserRole(id=str(uuid.uuid4()), profile_id=p.id, role_id=role_obj.id))
    db.flush()
    return p


def _grant(db: Session, role_name: str, perm_name: str) -> None:
    role = db.query(Role).filter(Role.name == role_name).first()
    if not role:
        return
    perm = db.query(Permission).filter(Permission.name == perm_name).first()
    if not perm:
        r, a = perm_name.split(".", 1)
        perm = Permission(id=str(uuid.uuid4()), name=perm_name, resource=r, action=a)
        db.add(perm)
        db.flush()
    if not db.query(RolePermission).filter(
        RolePermission.role_id == role.id, RolePermission.permission_id == perm.id
    ).first():
        db.add(RolePermission(id=str(uuid.uuid4()), role_id=role.id, permission_id=perm.id))
        db.flush()


def _product(db: Session) -> Product:
    p = Product(
        id=str(uuid.uuid4()),
        name="Test Product",
        slug=f"tp-{uuid.uuid4().hex[:6]}",
        price=Decimal("49.99"),
        sku=f"SKU-{uuid.uuid4().hex[:6]}",
        status="published",
        is_featured=False,
    )
    db.add(p)
    db.flush()
    return p


def _delivered_order(db: Session, profile: Profile, product: Product) -> Order:
    order = Order(
        id=str(uuid.uuid4()),
        profile_id=profile.id,
        order_number=f"ORD-{uuid.uuid4().hex[:8].upper()}",
        status="delivered",
        payment_status="succeeded",
        subtotal=Decimal("49.99"),
        shipping_amount=Decimal("0"),
        tax_amount=Decimal("0"),
        discount_amount=Decimal("0"),
        total_amount=Decimal("49.99"),
        shipping_full_name="Test",
        shipping_address_line_1="1 Main St",
        shipping_city="NYC",
        shipping_postal_code="10001",
        shipping_country="US",
        billing_full_name="Test",
        billing_address_line_1="1 Main St",
        billing_city="NYC",
        billing_postal_code="10001",
        billing_country="US",
    )
    db.add(order)
    db.flush()
    item = OrderItem(
        id=str(uuid.uuid4()),
        order_id=order.id,
        product_id=product.id,
        product_name=product.name,
        product_sku=product.sku,
        size="M",
        color="Black",
        quantity=1,
        unit_price=product.price,
        total_price=product.price,
    )
    db.add(item)
    db.flush()
    return order


def _mock_token(profile: Profile):
    return patch(
        "app.dependencies.auth.verify_supabase_token",
        new=AsyncMock(return_value={
            "id": profile.supabase_user_id,
            "email": profile.email,
            "email_confirmed_at": "2024-01-01T00:00:00Z",
            "user_metadata": {},
        }),
    )


def _auth(profile: Profile) -> dict:
    return {"Authorization": "Bearer test-token"}


# ===========================
# Reviews
# ===========================

class TestReviews:
    def test_list_reviews_public(self, client: TestClient, db_session: Session) -> None:
        prod = _product(db_session)
        response = client.get(f"/api/v1/products/{prod.id}/reviews")
        assert response.status_code == 200
        data = response.json()
        assert "items" in data["data"]

    def test_submit_review_unauthenticated(
        self, client: TestClient, db_session: Session
    ) -> None:
        prod = _product(db_session)
        response = client.post(
            f"/api/v1/products/{prod.id}/reviews",
            params={"rating": 5},
        )
        assert response.status_code == 401

    def test_submit_review_verified_purchase(
        self, client: TestClient, db_session: Session
    ) -> None:
        user = _profile(db_session)
        prod = _product(db_session)
        _delivered_order(db_session, user, prod)

        with _mock_token(user):
            response = client.post(
                f"/api/v1/products/{prod.id}/reviews",
                params={"rating": 5, "title": "Great!", "body": "Loved it"},
                headers=_auth(user),
            )

        assert response.status_code == 200
        data = response.json()["data"]
        assert data["is_verified_purchase"] is True
        assert data["is_approved"] is False  # Pending moderation

    def test_submit_review_not_purchased(
        self, client: TestClient, db_session: Session
    ) -> None:
        user = _profile(db_session)
        prod = _product(db_session)

        with _mock_token(user):
            response = client.post(
                f"/api/v1/products/{prod.id}/reviews",
                params={"rating": 4, "title": "Nice"},
                headers=_auth(user),
            )

        assert response.status_code == 200
        data = response.json()["data"]
        assert data["is_verified_purchase"] is False

    def test_duplicate_review_rejected(
        self, client: TestClient, db_session: Session
    ) -> None:
        user = _profile(db_session)
        prod = _product(db_session)

        with _mock_token(user):
            client.post(
                f"/api/v1/products/{prod.id}/reviews",
                params={"rating": 5},
                headers=_auth(user),
            )
            response = client.post(
                f"/api/v1/products/{prod.id}/reviews",
                params={"rating": 4},
                headers=_auth(user),
            )

        assert response.status_code == 409

    def test_only_approved_reviews_visible_publicly(
        self, client: TestClient, db_session: Session
    ) -> None:
        _roles(db_session)
        reviewer = _profile(db_session, email="reviewer@test.com")
        prod = _product(db_session)
        review = Review(
            id=str(uuid.uuid4()),
            product_id=prod.id,
            profile_id=reviewer.id,  # real profile ID
            rating=5,
            reviewer_name="Test",
            is_verified_purchase=False,
            is_approved=False,  # NOT approved
        )
        db_session.add(review)
        db_session.flush()

        response = client.get(f"/api/v1/products/{prod.id}/reviews")
        assert response.status_code == 200
        items = response.json()["data"]["items"]
        assert not any(r["id"] == review.id for r in items)

    def test_admin_can_moderate_reviews(
        self, client: TestClient, db_session: Session
    ) -> None:
        admin = _profile(db_session, email="admin@test.com", role="admin")
        _grant(db_session, "admin", "products.update")
        reviewer = _profile(db_session, email="reviewer2@test.com")
        prod = _product(db_session)

        review = Review(
            id=str(uuid.uuid4()),
            product_id=prod.id,
            profile_id=reviewer.id,
            rating=4,
            reviewer_name="Customer",
            is_verified_purchase=True,
            is_approved=False,
        )
        db_session.add(review)
        db_session.flush()

        with _mock_token(admin):
            response = client.patch(
                f"/api/v1/admin/reviews/{review.id}",
                params={"is_approved": True},
                headers=_auth(admin),
            )

        assert response.status_code == 200
        assert response.json()["data"]["is_approved"] is True

    def test_customer_cannot_moderate_reviews(
        self, client: TestClient, db_session: Session
    ) -> None:
        user = _profile(db_session)
        reviewer = _profile(db_session, email="reviewer3@test.com")
        prod = _product(db_session)
        review = Review(
            id=str(uuid.uuid4()),
            product_id=prod.id,
            profile_id=reviewer.id,
            rating=3,
            reviewer_name="Someone",
            is_verified_purchase=False,
            is_approved=False,
        )
        db_session.add(review)
        db_session.flush()

        with _mock_token(user):
            response = client.patch(
                f"/api/v1/admin/reviews/{review.id}",
                params={"is_approved": True},
                headers=_auth(user),
            )

        assert response.status_code in (401, 403)

    def test_invalid_rating_rejected(
        self, client: TestClient, db_session: Session
    ) -> None:
        user = _profile(db_session)
        prod = _product(db_session)

        with _mock_token(user):
            response = client.post(
                f"/api/v1/products/{prod.id}/reviews",
                params={"rating": 6},  # out of range
                headers=_auth(user),
            )

        assert response.status_code == 400


# ===========================
# CMS Content
# ===========================

class TestContent:
    def test_homepage_content_public(self, client: TestClient) -> None:
        response = client.get("/api/v1/content/homepage")
        assert response.status_code == 200
        data = response.json()["data"]
        assert "sections" in data

    def test_faqs_public(self, client: TestClient, db_session: Session) -> None:
        from app.models.cms import FAQ
        faq = FAQ(
            id=str(uuid.uuid4()),
            question="How do I return?",
            answer="Email us.",
            category="returns",
            position=0,
            is_active=True,
        )
        db_session.add(faq)
        db_session.flush()

        response = client.get("/api/v1/content/faqs")
        assert response.status_code == 200
        items = response.json()["data"]
        assert any(f["question"] == "How do I return?" for f in items)

    def test_page_not_found(self, client: TestClient) -> None:
        response = client.get("/api/v1/content/pages/nonexistent-slug")
        assert response.status_code == 404

    def test_unpublished_page_not_accessible(
        self, client: TestClient, db_session: Session
    ) -> None:
        from app.models.cms import Page
        page = Page(
            id=str(uuid.uuid4()),
            title="Draft",
            slug="draft-page",
            content="secret",
            is_published=False,
        )
        db_session.add(page)
        db_session.flush()

        response = client.get("/api/v1/content/pages/draft-page")
        assert response.status_code == 404

    def test_admin_content_requires_auth(self, client: TestClient) -> None:
        response = client.get("/api/v1/admin/content/pages")
        assert response.status_code == 401


# ===========================
# Notifications
# ===========================

class TestNotifications:
    def test_notifications_requires_auth(self, client: TestClient) -> None:
        response = client.get("/api/v1/notifications")
        assert response.status_code == 401

    def test_get_notifications(
        self, client: TestClient, db_session: Session
    ) -> None:
        user = _profile(db_session)
        from app.models.commerce import Notification
        n = Notification(
            id=str(uuid.uuid4()),
            profile_id=user.id,
            type="order_confirmed",
            title="Order confirmed",
            message="Your order #123 is confirmed.",
            is_read=False,
        )
        db_session.add(n)
        db_session.flush()

        with _mock_token(user):
            response = client.get("/api/v1/notifications", headers=_auth(user))

        assert response.status_code == 200
        items = response.json()["data"]["items"]
        assert any(item["id"] == n.id for item in items)

    def test_mark_notification_read(
        self, client: TestClient, db_session: Session
    ) -> None:
        user = _profile(db_session)
        from app.models.commerce import Notification
        n = Notification(
            id=str(uuid.uuid4()),
            profile_id=user.id,
            type="order_shipped",
            title="Shipped",
            message="Your order shipped.",
            is_read=False,
        )
        db_session.add(n)
        db_session.flush()

        with _mock_token(user):
            response = client.patch(
                f"/api/v1/notifications/{n.id}/read",
                headers=_auth(user),
            )

        assert response.status_code == 200


# ===========================
# Analytics
# ===========================

class TestAnalytics:
    def test_track_event_anonymous(self, client: TestClient) -> None:
        response = client.post(
            "/api/v1/analytics/event",
            json={"event_type": "page_view", "page_url": "/shop"},
        )
        assert response.status_code == 200

    def test_track_unknown_event_ignored(self, client: TestClient) -> None:
        response = client.post(
            "/api/v1/analytics/event",
            json={"event_type": "unknown_bad_event"},
        )
        assert response.status_code == 200

    def test_analytics_overview_requires_admin(
        self, client: TestClient, db_session: Session
    ) -> None:
        user = _profile(db_session)
        with _mock_token(user):
            response = client.get(
                "/api/v1/admin/analytics/overview",
                headers=_auth(user),
            )
        assert response.status_code in (401, 403)

    def test_analytics_overview_admin(
        self, client: TestClient, db_session: Session
    ) -> None:
        admin = _profile(db_session, email="admin@test.com", role="admin")
        _grant(db_session, "admin", "analytics.read")

        with _mock_token(admin):
            response = client.get(
                "/api/v1/admin/analytics/overview",
                headers=_auth(admin),
            )

        assert response.status_code == 200
        data = response.json()["data"]
        assert "revenue" in data
        assert "orders" in data
        assert "customers" in data
