"""
Tests for auth endpoints.
Covers: unauthenticated access, profile fetch, admin-only endpoints.

These tests mock Supabase token verification so we never need real credentials.
"""

from __future__ import annotations

import uuid
from unittest.mock import AsyncMock, patch

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.auth import Profile, Role, UserRole


def _ensure_roles(db: Session) -> None:
    """Seed system roles if they don't already exist."""
    for role_name in ("customer", "admin", "super_admin"):
        if not db.query(Role).filter(Role.name == role_name).first():
            db.add(Role(id=str(uuid.uuid4()), name=role_name, is_system=True))
    db.flush()


def _make_profile(db: Session, email: str = "test@example.com", role: str = "customer") -> Profile:
    """Helper: create a profile + role assignment in the test DB."""
    _ensure_roles(db)

    profile = Profile(
        id=str(uuid.uuid4()),
        supabase_user_id=str(uuid.uuid4()),
        email=email,
        full_name="Test User",
        is_active=True,
        email_verified=True,
    )
    db.add(profile)
    db.flush()

    role_obj = db.query(Role).filter(Role.name == role).first()
    if role_obj:
        user_role = UserRole(
            id=str(uuid.uuid4()),
            profile_id=profile.id,
            role_id=role_obj.id,
        )
        db.add(user_role)

    db.flush()
    return profile


def _mock_token_response(profile: Profile) -> dict:
    """Build a mock Supabase token verification response."""
    return {
        "id": profile.supabase_user_id,
        "email": profile.email,
        "email_confirmed_at": "2024-01-01T00:00:00Z",
        "user_metadata": {"full_name": profile.full_name},
    }


class TestUnauthenticated:
    """Unauthenticated requests must return 401, never 500."""

    def test_profile_requires_auth(self, client: TestClient) -> None:
        response = client.get("/api/v1/auth/profile")
        assert response.status_code == 401
        data = response.json()
        assert data["success"] is False
        assert "error" in data

    def test_admin_customers_requires_auth(self, client: TestClient) -> None:
        response = client.get("/api/v1/auth/admin/customers")
        assert response.status_code in (401, 403)

    def test_invalid_token_returns_401(self, client: TestClient) -> None:
        response = client.get(
            "/api/v1/auth/profile",
            headers={"Authorization": "Bearer not-a-real-token"},
        )
        assert response.status_code == 401


class TestProfileEndpoint:
    """Authenticated profile fetch."""

    def test_get_my_profile_success(
        self, client: TestClient, db_session: Session
    ) -> None:
        profile = _make_profile(db_session, email="customer@test.com")

        with patch(
            "app.dependencies.auth.verify_supabase_token",
            new=AsyncMock(return_value=_mock_token_response(profile)),
        ):
            response = client.get(
                "/api/v1/auth/profile",
                headers={"Authorization": "Bearer valid-token"},
            )

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["data"]["email"] == "customer@test.com"
        assert "role" in data["data"]
        assert "permissions" in data["data"]

    def test_profile_not_found_creates_new(
        self, client: TestClient, db_session: Session
    ) -> None:
        """A valid token for a user not yet in DB creates their profile."""
        new_supabase_id = str(uuid.uuid4())
        token_data = {
            "id": new_supabase_id,
            "email": "newuser@test.com",
            "email_confirmed_at": "2024-01-01T00:00:00Z",
            "user_metadata": {"full_name": "New User"},
        }

        with patch(
            "app.dependencies.auth.verify_supabase_token",
            new=AsyncMock(return_value=token_data),
        ):
            response = client.get(
                "/api/v1/auth/profile",
                headers={"Authorization": "Bearer valid-token"},
            )

        assert response.status_code == 200
        data = response.json()
        assert data["data"]["email"] == "newuser@test.com"

    def test_update_profile(
        self, client: TestClient, db_session: Session
    ) -> None:
        profile = _make_profile(db_session, email="update@test.com")

        with patch(
            "app.dependencies.auth.verify_supabase_token",
            new=AsyncMock(return_value=_mock_token_response(profile)),
        ):
            response = client.patch(
                "/api/v1/auth/profile",
                json={"full_name": "Updated Name", "phone": "+1234567890"},
                headers={"Authorization": "Bearer valid-token"},
            )

        assert response.status_code == 200
        data = response.json()
        assert data["data"]["full_name"] == "Updated Name"
        assert data["data"]["phone"] == "+1234567890"


class TestAdminCustomers:
    """Admin-only customer management endpoints."""

    def test_customer_cannot_list_customers(
        self, client: TestClient, db_session: Session
    ) -> None:
        """Regular customers must not access admin customer list."""
        profile = _make_profile(db_session, role="customer")

        with patch(
            "app.core.jwt.verify_supabase_token",
            new=AsyncMock(return_value=_mock_token_response(profile)),
        ):
            response = client.get(
                "/api/v1/auth/admin/customers",
                headers={"Authorization": "Bearer valid-token"},
            )

        # Must be 401 or 403, never 200
        assert response.status_code in (401, 403)

    def test_admin_can_list_customers(
        self, client: TestClient, db_session: Session
    ) -> None:
        """Admins with customers.read permission can list customers."""
        from app.models.auth import Permission, RolePermission

        admin_profile = _make_profile(db_session, email="admin@test.com", role="admin")

        # Grant customers.read permission to admin role
        admin_role = db_session.query(Role).filter(Role.name == "admin").first()
        if admin_role:
            perm = Permission(
                id=str(uuid.uuid4()),
                name="customers.read",
                resource="customers",
                action="read",
            )
            db_session.add(perm)
            db_session.flush()
            role_perm = RolePermission(
                id=str(uuid.uuid4()),
                role_id=admin_role.id,
                permission_id=perm.id,
            )
            db_session.add(role_perm)
            db_session.flush()

        with patch(
            "app.dependencies.auth.verify_supabase_token",
            new=AsyncMock(return_value=_mock_token_response(admin_profile)),
        ):
            response = client.get(
                "/api/v1/auth/admin/customers",
                headers={"Authorization": "Bearer valid-token"},
            )

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "items" in data["data"]
        assert "pagination" in data["data"]

    def test_idor_protection(
        self, client: TestClient, db_session: Session
    ) -> None:
        """Customer A cannot access Customer B's profile via admin endpoint."""
        customer_a = _make_profile(db_session, email="a@test.com", role="customer")
        customer_b = _make_profile(db_session, email="b@test.com", role="customer")

        with patch(
            "app.dependencies.auth.verify_supabase_token",
            new=AsyncMock(return_value=_mock_token_response(customer_a)),
        ):
            response = client.get(
                f"/api/v1/auth/admin/customers/{customer_b.id}",
                headers={"Authorization": "Bearer valid-token"},
            )

        assert response.status_code in (401, 403)


class TestResponseFormat:
    """All responses follow the standard format."""

    def test_error_response_format(self, client: TestClient) -> None:
        response = client.get("/api/v1/auth/profile")
        data = response.json()
        assert "success" in data
        assert data["success"] is False
        assert "error" in data
        assert "code" in data["error"]
        assert "message" in data["error"]

    def test_success_response_format(
        self, client: TestClient, db_session: Session
    ) -> None:
        profile = _make_profile(db_session)
        with patch(
            "app.dependencies.auth.verify_supabase_token",
            new=AsyncMock(return_value=_mock_token_response(profile)),
        ):
            response = client.get(
                "/api/v1/auth/profile",
                headers={"Authorization": "Bearer valid-token"},
            )

        data = response.json()
        assert "success" in data
        assert data["success"] is True
        assert "data" in data
        assert "message" in data
