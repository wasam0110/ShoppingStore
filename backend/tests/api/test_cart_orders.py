"""
Cart, checkout, and order security tests.
Key: IDOR protection, inventory limits, price manipulation prevention.
"""

from __future__ import annotations

import uuid
from decimal import Decimal
from unittest.mock import AsyncMock, patch

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.auth import Profile, Role, UserRole
from app.models.cart import Cart, CartItem
from app.models.order import Order, OrderItem, Payment
from app.models.product import Category, Product, ProductVariant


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
        full_name="Test",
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


def _product(db: Session, stock: int = 10) -> tuple[Product, ProductVariant]:
    prod = Product(
        id=str(uuid.uuid4()),
        name="Test Tee",
        slug=f"test-tee-{uuid.uuid4().hex[:6]}",
        price=Decimal("39.99"),
        sku=f"SKU-{uuid.uuid4().hex[:6]}",
        status="published",
        is_featured=False,
    )
    db.add(prod)
    db.flush()
    variant = ProductVariant(
        id=str(uuid.uuid4()),
        product_id=prod.id,
        sku=f"VAR-{uuid.uuid4().hex[:6]}",
        size="M",
        color="Black",
        price=Decimal("39.99"),
        stock_quantity=stock,
        reserved_quantity=0,
        low_stock_threshold=5,
        is_active=True,
    )
    db.add(variant)
    db.flush()
    return prod, variant


def _order(db: Session, profile: Profile, status: str = "delivered") -> Order:
    order = Order(
        id=str(uuid.uuid4()),
        profile_id=profile.id,
        order_number=f"ORD-{uuid.uuid4().hex[:8].upper()}",
        status=status,
        payment_status="succeeded",
        subtotal=Decimal("39.99"),
        shipping_amount=Decimal("0"),
        tax_amount=Decimal("0"),
        discount_amount=Decimal("0"),
        total_amount=Decimal("39.99"),
        shipping_full_name="Test User",
        shipping_address_line_1="123 Main St",
        shipping_city="New York",
        shipping_postal_code="10001",
        shipping_country="US",
        billing_full_name="Test User",
        billing_address_line_1="123 Main St",
        billing_city="New York",
        billing_postal_code="10001",
        billing_country="US",
    )
    db.add(order)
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


class TestCart:
    def test_get_empty_cart(self, client: TestClient, db_session: Session) -> None:
        user = _profile(db_session)
        with _mock_token(user):
            resp = client.get("/api/v1/cart", headers=_auth(user))
        assert resp.status_code == 200
        data = resp.json()["data"]
        assert data["items"] == []
        assert data["item_count"] == 0

    def test_add_item_to_cart(self, client: TestClient, db_session: Session) -> None:
        user = _profile(db_session)
        prod, variant = _product(db_session, stock=10)

        with _mock_token(user):
            resp = client.post(
                "/api/v1/cart/items",
                json={"product_id": prod.id, "variant_id": variant.id, "quantity": 2},
                headers=_auth(user),
            )
        assert resp.status_code == 200
        data = resp.json()["data"]
        assert data["item_count"] == 2

    def test_cannot_add_more_than_stock(self, client: TestClient, db_session: Session) -> None:
        """Stock enforcement: requesting more than available must fail."""
        user = _profile(db_session)
        prod, variant = _product(db_session, stock=3)

        with _mock_token(user):
            resp = client.post(
                "/api/v1/cart/items",
                json={"product_id": prod.id, "variant_id": variant.id, "quantity": 5},
                headers=_auth(user),
            )
        assert resp.status_code == 409

    def test_cannot_add_out_of_stock(self, client: TestClient, db_session: Session) -> None:
        user = _profile(db_session)
        prod, variant = _product(db_session, stock=0)

        with _mock_token(user):
            resp = client.post(
                "/api/v1/cart/items",
                json={"product_id": prod.id, "variant_id": variant.id, "quantity": 1},
                headers=_auth(user),
            )
        assert resp.status_code == 409

    def test_cannot_add_draft_product(self, client: TestClient, db_session: Session) -> None:
        """Draft products must not be purchasable."""
        user = _profile(db_session)
        prod, variant = _product(db_session, stock=10)
        prod.status = "draft"
        db_session.flush()

        with _mock_token(user):
            resp = client.post(
                "/api/v1/cart/items",
                json={"product_id": prod.id, "variant_id": variant.id, "quantity": 1},
                headers=_auth(user),
            )
        assert resp.status_code == 404

    def test_remove_item_from_cart(self, client: TestClient, db_session: Session) -> None:
        user = _profile(db_session)
        prod, variant = _product(db_session, stock=5)

        with _mock_token(user):
            # Add
            resp = client.post(
                "/api/v1/cart/items",
                json={"product_id": prod.id, "variant_id": variant.id, "quantity": 1},
                headers=_auth(user),
            )
            item_id = resp.json()["data"]["items"][0]["id"]
            # Remove
            resp2 = client.delete(f"/api/v1/cart/items/{item_id}", headers=_auth(user))
        assert resp2.status_code == 200
        assert resp2.json()["data"]["item_count"] == 0

    def test_clear_cart(self, client: TestClient, db_session: Session) -> None:
        user = _profile(db_session)
        prod, variant = _product(db_session, stock=5)

        with _mock_token(user):
            client.post(
                "/api/v1/cart/items",
                json={"product_id": prod.id, "variant_id": variant.id, "quantity": 2},
                headers=_auth(user),
            )
            resp = client.delete("/api/v1/cart", headers=_auth(user))
        assert resp.status_code == 200
        assert resp.json()["data"]["item_count"] == 0

    def test_unauthenticated_cart_returns_401(self, client: TestClient) -> None:
        resp = client.get("/api/v1/cart")
        assert resp.status_code == 401


class TestOrderSecurity:
    def test_customer_cannot_access_other_order(
        self, client: TestClient, db_session: Session
    ) -> None:
        """IDOR test: Customer A cannot access Customer B's order."""
        user_a = _profile(db_session, email="a@test.com")
        user_b = _profile(db_session, email="b@test.com")
        order_b = _order(db_session, user_b)

        with _mock_token(user_a):
            resp = client.get(f"/api/v1/orders/{order_b.id}", headers=_auth(user_a))

        # Must be 403 (or 404 for security-through-obscurity) — never 200
        assert resp.status_code in (403, 404)

    def test_customer_can_access_own_order(
        self, client: TestClient, db_session: Session
    ) -> None:
        user = _profile(db_session)
        order = _order(db_session, user)

        with _mock_token(user):
            resp = client.get(f"/api/v1/orders/{order.id}", headers=_auth(user))

        assert resp.status_code == 200
        assert resp.json()["data"]["id"] == order.id

    def test_cannot_cancel_delivered_order(
        self, client: TestClient, db_session: Session
    ) -> None:
        user = _profile(db_session)
        order = _order(db_session, user, status="delivered")

        with _mock_token(user):
            resp = client.post(f"/api/v1/orders/{order.id}/cancel", headers=_auth(user))

        assert resp.status_code == 400

    def test_can_cancel_pending_order(
        self, client: TestClient, db_session: Session
    ) -> None:
        user = _profile(db_session)
        prod, variant = _product(db_session)
        order = _order(db_session, user, status="pending")

        item = OrderItem(
            id=str(uuid.uuid4()),
            order_id=order.id,
            product_id=prod.id,
            variant_id=variant.id,
            product_name="Test",
            product_sku="SKU-001",
            size="M",
            color="Black",
            quantity=2,
            unit_price=Decimal("39.99"),
            total_price=Decimal("79.98"),
        )
        db_session.add(item)
        db_session.flush()

        with _mock_token(user):
            resp = client.post(f"/api/v1/orders/{order.id}/cancel", headers=_auth(user))

        assert resp.status_code == 200
        assert resp.json()["data"]["status"] == "cancelled"

    def test_admin_endpoint_requires_auth(self, client: TestClient) -> None:
        resp = client.get("/api/v1/admin/orders")
        assert resp.status_code == 401

    def test_list_orders_returns_only_own(
        self, client: TestClient, db_session: Session
    ) -> None:
        user_a = _profile(db_session, email="mine@test.com")
        user_b = _profile(db_session, email="other@test.com")
        _order(db_session, user_a)
        _order(db_session, user_b)  # should NOT appear in user_a's list

        with _mock_token(user_a):
            resp = client.get("/api/v1/orders", headers=_auth(user_a))

        assert resp.status_code == 200
        orders = resp.json()["data"]["items"]
        assert all(o["id"] != str(user_b.id) for o in orders)
        # Only user_a's order should be returned
        assert len(orders) == 1


class TestWishlist:
    def test_add_to_wishlist(self, client: TestClient, db_session: Session) -> None:
        user = _profile(db_session)
        prod, _ = _product(db_session)

        with _mock_token(user):
            resp = client.post(f"/api/v1/wishlist/items/{prod.id}", headers=_auth(user))

        assert resp.status_code == 200
        items = resp.json()["data"]
        assert any(i["product_id"] == prod.id for i in items)

    def test_remove_from_wishlist(self, client: TestClient, db_session: Session) -> None:
        user = _profile(db_session)
        prod, _ = _product(db_session)

        with _mock_token(user):
            client.post(f"/api/v1/wishlist/items/{prod.id}", headers=_auth(user))
            resp = client.delete(f"/api/v1/wishlist/items/{prod.id}", headers=_auth(user))

        assert resp.status_code == 200
        items = resp.json()["data"]
        assert not any(i["product_id"] == prod.id for i in items)

    def test_wishlist_idempotent_add(self, client: TestClient, db_session: Session) -> None:
        """Adding the same product twice should not duplicate."""
        user = _profile(db_session)
        prod, _ = _product(db_session)

        with _mock_token(user):
            client.post(f"/api/v1/wishlist/items/{prod.id}", headers=_auth(user))
            resp = client.post(f"/api/v1/wishlist/items/{prod.id}", headers=_auth(user))

        assert resp.status_code == 200
        items = resp.json()["data"]
        matching = [i for i in items if i["product_id"] == prod.id]
        assert len(matching) == 1
