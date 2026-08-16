"""
Product catalog tests.
Covers: CRUD, auth enforcement, slug conflicts, inventory adjustments.
"""

from __future__ import annotations

import uuid
from decimal import Decimal
from unittest.mock import AsyncMock, patch

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.auth import Permission, Profile, Role, RolePermission, UserRole
from app.models.product import Category, Collection, Product, ProductVariant


def _ensure_roles(db: Session) -> None:
    for name in ("customer", "admin", "super_admin"):
        if not db.query(Role).filter(Role.name == name).first():
            db.add(Role(id=str(uuid.uuid4()), name=name, is_system=True))
    db.flush()


def _make_profile(db: Session, email: str = "admin@test.com", role: str = "admin") -> Profile:
    _ensure_roles(db)
    profile = Profile(
        id=str(uuid.uuid4()),
        supabase_user_id=str(uuid.uuid4()),
        email=email,
        full_name="Test",
        is_active=True,
        email_verified=True,
    )
    db.add(profile)
    db.flush()

    role_obj = db.query(Role).filter(Role.name == role).first()
    if role_obj:
        db.add(UserRole(id=str(uuid.uuid4()), profile_id=profile.id, role_id=role_obj.id))

    db.flush()
    return profile


def _grant_permission(db: Session, role_name: str, perm_name: str) -> None:
    """Grant a permission to a role (idempotent)."""
    role = db.query(Role).filter(Role.name == role_name).first()
    if not role:
        return
    perm = db.query(Permission).filter(Permission.name == perm_name).first()
    if not perm:
        resource, action = perm_name.split(".", 1)
        perm = Permission(
            id=str(uuid.uuid4()),
            name=perm_name,
            resource=resource,
            action=action,
        )
        db.add(perm)
        db.flush()
    existing = db.query(RolePermission).filter(
        RolePermission.role_id == role.id,
        RolePermission.permission_id == perm.id,
    ).first()
    if not existing:
        db.add(RolePermission(
            id=str(uuid.uuid4()),
            role_id=role.id,
            permission_id=perm.id,
        ))
        db.flush()


def _auth_headers(profile: Profile) -> dict:
    return {"Authorization": "Bearer test-token"}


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


def _make_category(db: Session, name: str = "T-Shirts", slug: str = "t-shirts") -> Category:
    cat = Category(
        id=str(uuid.uuid4()),
        name=name,
        slug=slug,
        is_active=True,
        position=0,
    )
    db.add(cat)
    db.flush()
    return cat


def _make_product(db: Session, category: Category | None = None) -> Product:
    product = Product(
        id=str(uuid.uuid4()),
        name="Test Product",
        slug=f"test-product-{uuid.uuid4().hex[:6]}",
        price=Decimal("49.99"),
        sku=f"SKU-{uuid.uuid4().hex[:6]}",
        status="published",
        is_featured=False,
    )
    if category:
        product.category_id = category.id
    db.add(product)
    db.flush()
    return product


def _make_variant(db: Session, product: Product, size: str = "M", color: str = "Black", stock: int = 10) -> ProductVariant:
    variant = ProductVariant(
        id=str(uuid.uuid4()),
        product_id=product.id,
        sku=f"VAR-{uuid.uuid4().hex[:6]}",
        size=size,
        color=color,
        price=product.price,
        stock_quantity=stock,
        reserved_quantity=0,
        low_stock_threshold=5,
        is_active=True,
    )
    db.add(variant)
    db.flush()
    return variant


# ===========================
# Public Endpoints
# ===========================

class TestPublicCatalog:
    def test_list_categories_public(self, client: TestClient, db_session: Session) -> None:
        _make_category(db_session)
        response = client.get("/api/v1/categories")
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert isinstance(data["data"], list)

    def test_list_collections_public(self, client: TestClient, db_session: Session) -> None:
        col = Collection(
            id=str(uuid.uuid4()),
            name="New Arrivals",
            slug="new-arrivals",
            is_active=True,
            position=0,
        )
        db_session.add(col)
        db_session.flush()
        response = client.get("/api/v1/collections")
        assert response.status_code == 200
        assert response.json()["success"] is True

    def test_list_products_public(self, client: TestClient, db_session: Session) -> None:
        cat = _make_category(db_session)
        _make_product(db_session, category=cat)
        response = client.get("/api/v1/products")
        assert response.status_code == 200
        data = response.json()
        assert "items" in data["data"]
        assert "pagination" in data["data"]

    def test_get_product_by_slug(self, client: TestClient, db_session: Session) -> None:
        product = _make_product(db_session)
        response = client.get(f"/api/v1/products/slug/{product.slug}")
        assert response.status_code == 200
        assert response.json()["data"]["slug"] == product.slug

    def test_draft_product_not_visible_public(self, client: TestClient, db_session: Session) -> None:
        product = _make_product(db_session)
        product.status = "draft"
        db_session.flush()
        response = client.get(f"/api/v1/products/{product.id}")
        assert response.status_code == 404

    def test_featured_products(self, client: TestClient, db_session: Session) -> None:
        product = _make_product(db_session)
        product.is_featured = True
        db_session.flush()
        response = client.get("/api/v1/products/featured")
        assert response.status_code == 200

    def test_search_products(self, client: TestClient, db_session: Session) -> None:
        product = _make_product(db_session)
        product.name = "Unique Winter Jacket"
        db_session.flush()
        response = client.get("/api/v1/search?q=Winter")
        assert response.status_code == 200

    def test_sale_products(self, client: TestClient, db_session: Session) -> None:
        product = _make_product(db_session)
        product.compare_at_price = Decimal("79.99")
        db_session.flush()
        response = client.get("/api/v1/products/sale")
        assert response.status_code == 200


# ===========================
# Admin Product CRUD
# ===========================

class TestAdminProducts:
    def test_create_product_requires_auth(self, client: TestClient) -> None:
        response = client.post("/api/v1/admin/products", json={"name": "Test"})
        assert response.status_code in (401, 403)

    def test_create_product_success(self, client: TestClient, db_session: Session) -> None:
        admin = _make_profile(db_session)
        _grant_permission(db_session, "admin", "products.create")

        payload = {
            "name": "Premium Hoodie",
            "slug": "premium-hoodie",
            "price": "89.99",
            "sku": "HOOD-001",
            "variants": [
                {
                    "sku": "HOOD-001-M-BLK",
                    "size": "M",
                    "color": "Black",
                    "price": "89.99",
                    "stock_quantity": 20,
                }
            ],
        }
        with _mock_token(admin):
            response = client.post(
                "/api/v1/admin/products",
                json=payload,
                headers=_auth_headers(admin),
            )

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["data"]["slug"] == "premium-hoodie"
        assert data["data"]["status"] == "draft"  # created as draft

    def test_duplicate_slug_rejected(self, client: TestClient, db_session: Session) -> None:
        admin = _make_profile(db_session)
        _grant_permission(db_session, "admin", "products.create")
        _make_product(db_session)  # creates product with a slug

        product = _make_product(db_session)
        existing_slug = product.slug

        with _mock_token(admin):
            response = client.post(
                "/api/v1/admin/products",
                json={"name": "Duplicate", "slug": existing_slug, "price": "50.00", "sku": "NEW-SKU-001"},
                headers=_auth_headers(admin),
            )
        assert response.status_code == 409

    def test_publish_product_requires_variant(self, client: TestClient, db_session: Session) -> None:
        admin = _make_profile(db_session)
        _grant_permission(db_session, "admin", "products.update")
        product = _make_product(db_session)
        product.status = "draft"
        db_session.flush()

        with _mock_token(admin):
            response = client.post(
                f"/api/v1/admin/products/{product.id}/publish",
                headers=_auth_headers(admin),
            )
        # No variants → validation error
        assert response.status_code == 422

    def test_publish_product_with_variant(self, client: TestClient, db_session: Session) -> None:
        admin = _make_profile(db_session)
        _grant_permission(db_session, "admin", "products.update")
        product = _make_product(db_session)
        product.status = "draft"
        _make_variant(db_session, product)
        db_session.flush()

        with _mock_token(admin):
            response = client.post(
                f"/api/v1/admin/products/{product.id}/publish",
                headers=_auth_headers(admin),
            )
        assert response.status_code == 200
        assert response.json()["data"]["status"] == "published"

    def test_cannot_delete_published_product(self, client: TestClient, db_session: Session) -> None:
        admin = _make_profile(db_session)
        _grant_permission(db_session, "admin", "products.delete")
        product = _make_product(db_session)
        assert product.status == "published"

        with _mock_token(admin):
            response = client.delete(
                f"/api/v1/admin/products/{product.id}",
                headers=_auth_headers(admin),
            )
        assert response.status_code == 422  # must archive first

    def test_customer_cannot_access_admin_products(
        self, client: TestClient, db_session: Session
    ) -> None:
        customer = _make_profile(db_session, email="cust@test.com", role="customer")
        with _mock_token(customer):
            response = client.get(
                "/api/v1/admin/products",
                headers=_auth_headers(customer),
            )
        assert response.status_code in (401, 403)


# ===========================
# Inventory
# ===========================

class TestInventory:
    def test_adjust_inventory_positive(self, client: TestClient, db_session: Session) -> None:
        admin = _make_profile(db_session)
        _grant_permission(db_session, "admin", "inventory.update")
        product = _make_product(db_session)
        variant = _make_variant(db_session, product, stock=10)

        with _mock_token(admin):
            response = client.post(
                f"/api/v1/admin/inventory/{variant.id}/adjust",
                json={"quantity": 5, "notes": "Restock"},
                headers=_auth_headers(admin),
            )
        assert response.status_code == 200
        assert response.json()["data"]["stock_quantity"] == 15

    def test_adjust_inventory_negative(self, client: TestClient, db_session: Session) -> None:
        admin = _make_profile(db_session)
        _grant_permission(db_session, "admin", "inventory.update")
        product = _make_product(db_session)
        variant = _make_variant(db_session, product, stock=10)

        with _mock_token(admin):
            response = client.post(
                f"/api/v1/admin/inventory/{variant.id}/adjust",
                json={"quantity": -3, "notes": "Damaged goods"},
                headers=_auth_headers(admin),
            )
        assert response.status_code == 200
        assert response.json()["data"]["stock_quantity"] == 7

    def test_cannot_reduce_below_zero(self, client: TestClient, db_session: Session) -> None:
        admin = _make_profile(db_session)
        _grant_permission(db_session, "admin", "inventory.update")
        product = _make_product(db_session)
        variant = _make_variant(db_session, product, stock=5)

        with _mock_token(admin):
            response = client.post(
                f"/api/v1/admin/inventory/{variant.id}/adjust",
                json={"quantity": -10},
                headers=_auth_headers(admin),
            )
        assert response.status_code == 422

    def test_low_stock_listing(self, client: TestClient, db_session: Session) -> None:
        admin = _make_profile(db_session)
        _grant_permission(db_session, "admin", "inventory.read")
        product = _make_product(db_session)
        variant = _make_variant(db_session, product, stock=2)
        variant.low_stock_threshold = 5  # stock (2) <= threshold (5)
        db_session.flush()

        with _mock_token(admin):
            response = client.get(
                "/api/v1/admin/inventory/low-stock",
                headers=_auth_headers(admin),
            )
        assert response.status_code == 200
        data = response.json()["data"]
        assert any(item["variant_id"] == variant.id for item in data)
