"""
Auth router — /api/v1/auth/*

Supabase Auth handles credentials. These endpoints handle:
- Profile sync on first login
- Current user profile fetch
- Profile updates
- Admin: customer management

The frontend sends Supabase JWTs; we verify them, never trust them blindly.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.responses import success_response
from app.dependencies.auth import (
    AdminUser,
    CurrentUser,
    OptionalUser,
    require_admin,
    require_permission,
)
from app.models.auth import Profile
from app.schemas.auth import ProfileWithRoleResponse, UpdateProfileRequest
from app.services.auth import AuthService
from app.services.audit import AuditService

router = APIRouter(prefix="/auth", tags=["auth"])


# ===========================
# Current User
# ===========================

@router.get("/profile", response_model=None)
async def get_my_profile(
    current_user: CurrentUser,
    db: Session = Depends(get_db),
) -> dict:
    """
    Get the authenticated user's profile with role and permissions.
    Called by the frontend on load to hydrate auth state.
    """
    service = AuthService(db)
    profile_response = service.get_profile_response(current_user)
    return success_response(
        data=profile_response.model_dump(),
        message="Profile retrieved",
    )


@router.patch("/profile", response_model=None)
async def update_my_profile(
    body: UpdateProfileRequest,
    current_user: CurrentUser,
    db: Session = Depends(get_db),
) -> dict:
    """Update the authenticated user's own profile."""
    service = AuthService(db)
    profile = service.update_profile(current_user, body)
    profile_response = service.get_profile_response(profile)
    return success_response(
        data=profile_response.model_dump(),
        message="Profile updated",
    )


# ===========================
# Admin: Customers
# ===========================

@router.get("/admin/customers", response_model=None)
async def list_customers(
    page: int = 1,
    limit: int = 24,
    search: str | None = None,
    current_user: Profile = Depends(require_permission("customers.read")),
    db: Session = Depends(get_db),
) -> dict:
    """Admin: list all customer profiles."""
    from app.core.responses import paginated_response

    limit = min(limit, 100)
    service = AuthService(db)
    profiles, total = service.list_profiles(page=page, limit=limit, search=search)

    items = [service.get_profile_response(p).model_dump() for p in profiles]
    return paginated_response(items=items, total=total, page=page, limit=limit)


@router.get("/admin/customers/{customer_id}", response_model=None)
async def get_customer(
    customer_id: str,
    current_user: Profile = Depends(require_permission("customers.read")),
    db: Session = Depends(get_db),
) -> dict:
    """Admin: get a single customer profile."""
    service = AuthService(db)
    profile = service.get_profile_by_id(customer_id)
    return success_response(
        data=service.get_profile_response(profile).model_dump(),
    )


@router.post("/admin/customers/{customer_id}/suspend", response_model=None)
async def suspend_customer(
    customer_id: str,
    request: Request,
    current_user: Profile = Depends(require_permission("customers.update")),
    db: Session = Depends(get_db),
) -> dict:
    """Admin: suspend a customer account."""
    service = AuthService(db)
    audit = AuditService(db)

    profile = service.get_profile_by_id(customer_id)
    service.suspend_profile(profile, actor=current_user)

    audit.log_action(
        action="customer_suspended",
        resource="profile",
        actor=current_user,
        resource_id=customer_id,
        ip_address=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent"),
        request_id=getattr(request.state, "request_id", None),
    )
    db.commit()

    return success_response(message="Customer suspended")


@router.post("/admin/customers/{customer_id}/roles/{role_name}", response_model=None)
async def assign_customer_role(
    customer_id: str,
    role_name: str,
    request: Request,
    current_user: Profile = Depends(require_permission("customers.update")),
    db: Session = Depends(get_db),
) -> dict:
    """Admin: assign a role to a customer."""
    service = AuthService(db)
    audit = AuditService(db)

    profile = service.get_profile_by_id(customer_id)
    service.assign_role(profile, role_name, actor=current_user)

    audit.log_action(
        action="role_changed",
        resource="profile",
        actor=current_user,
        resource_id=customer_id,
        details={"role": role_name, "action": "assigned"},
        ip_address=request.client.host if request.client else None,
    )
    db.commit()

    return success_response(message=f"Role '{role_name}' assigned")
