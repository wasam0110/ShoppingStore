"""
FastAPI authorization dependencies.

Usage:
    @router.get("/me")
    async def get_profile(user = Depends(require_authenticated_user())):
        ...

    @router.delete("/products/{id}")
    async def delete_product(user = Depends(require_permission("products.delete"))):
        ...

NEVER trust roles or permissions from the request body or query string.
All identity flows through the verified JWT → profile → roles.
"""

from __future__ import annotations

from functools import lru_cache
from typing import Annotated

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.exceptions import (
    AdminRequiredError,
    AuthenticationError,
    InvalidTokenError,
    PermissionDeniedError,
)
# Import at module level so tests can patch app.dependencies.auth.verify_supabase_token
from app.core.jwt import extract_bearer_token, verify_supabase_token
from app.core.logging import get_logger
from app.models.auth import Profile, Role, RolePermission, UserRole

logger = get_logger(__name__)

# HTTPBearer scheme — auto-extracts Authorization header
_bearer_scheme = HTTPBearer(auto_error=False)


# ===========================
# Current User Resolution
# ===========================

async def _get_current_user_optional(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme),
    db: Session = Depends(get_db),
) -> Profile | None:
    """
    Resolve the current user from the JWT token.
    Returns None if no valid token is present.
    Never raises — callers decide if auth is required.
    """
    if not credentials:
        return None

    token = credentials.credentials
    if not token:
        return None

    # Verify token with Supabase
    token_data = await verify_supabase_token(token)
    if not token_data:
        return None

    supabase_user_id = token_data.get("id")
    if not supabase_user_id:
        return None

    # Look up the application profile
    profile = (
        db.query(Profile)
        .filter(Profile.supabase_user_id == supabase_user_id, Profile.is_active.is_(True))
        .first()
    )

    if not profile:
        # Auto-create profile on first login
        profile = await _create_profile_from_token(token_data, db)

    return profile


async def _create_profile_from_token(
    token_data: dict, db: Session
) -> Profile | None:
    """
    Create an application profile for a new Supabase Auth user.
    Called automatically on first authenticated request.
    Assigns the default 'customer' role.
    """
    try:
        supabase_user_id = token_data.get("id", "")
        email = token_data.get("email", "")
        user_meta = token_data.get("user_metadata", {}) or {}
        full_name = (
            user_meta.get("full_name")
            or user_meta.get("name")
            or token_data.get("email", "").split("@")[0]
        )

        import uuid
        profile = Profile(
            id=str(uuid.uuid4()),
            supabase_user_id=supabase_user_id,
            email=email,
            full_name=full_name,
            avatar_url=user_meta.get("avatar_url"),
            email_verified=bool(token_data.get("email_confirmed_at")),
        )
        db.add(profile)
        db.flush()  # Get the profile ID

        # Assign default 'customer' role
        customer_role = db.query(Role).filter(Role.name == "customer").first()
        if customer_role:
            user_role = UserRole(
                id=str(uuid.uuid4()),
                profile_id=profile.id,
                role_id=customer_role.id,
            )
            db.add(user_role)

        db.commit()
        db.refresh(profile)
        logger.info(f"Created profile for new user: {email}")
        return profile

    except Exception as e:
        db.rollback()
        logger.error(f"Failed to create profile: {e}")
        return None


def _get_user_roles(profile: Profile, db: Session) -> list[str]:
    """Get role names for a profile."""
    user_roles = (
        db.query(UserRole)
        .join(Role)
        .filter(UserRole.profile_id == profile.id)
        .all()
    )
    return [ur.role.name for ur in user_roles if ur.role]


def _get_user_permissions(profile: Profile, db: Session) -> set[str]:
    """Get all permission strings for a profile via their roles."""
    from app.models.auth import Permission

    role_names = _get_user_roles(profile, db)
    if not role_names:
        return set()

    permissions = (
        db.query(Permission.name)
        .join(RolePermission)
        .join(Role)
        .filter(Role.name.in_(role_names))
        .all()
    )
    return {p.name for p in permissions}


# ===========================
# Dependency Factories
# ===========================

def require_authenticated_user():
    """
    Dependency: user must be authenticated.
    Returns the Profile object. Raises 401 if not authenticated.
    """
    async def _dependency(
        profile: Profile | None = Depends(_get_current_user_optional),
    ) -> Profile:
        if not profile:
            raise AuthenticationError()
        return profile

    return _dependency


def require_admin():
    """
    Dependency: user must have 'admin' or 'super_admin' role.
    Raises 403 if not an admin.
    ALWAYS verified server-side — never trusts frontend claims.
    """
    async def _dependency(
        profile: Profile | None = Depends(_get_current_user_optional),
        db: Session = Depends(get_db),
    ) -> Profile:
        if not profile:
            raise AuthenticationError()

        roles = _get_user_roles(profile, db)
        if not any(r in roles for r in ("admin", "super_admin")):
            raise AdminRequiredError()

        return profile

    return _dependency


def require_super_admin():
    """
    Dependency: user must have 'super_admin' role.
    Raises 403 for admins without super_admin.
    """
    async def _dependency(
        profile: Profile | None = Depends(_get_current_user_optional),
        db: Session = Depends(get_db),
    ) -> Profile:
        if not profile:
            raise AuthenticationError()

        roles = _get_user_roles(profile, db)
        if "super_admin" not in roles:
            raise PermissionDeniedError("Super admin access required")

        return profile

    return _dependency


def require_permission(permission: str):
    """
    Dependency: user must have a specific permission.

    Example:
        @router.delete("/products/{id}")
        async def delete(user = Depends(require_permission("products.delete"))):

    Raises 401 if not authenticated, 403 if missing the permission.
    """
    async def _dependency(
        profile: Profile | None = Depends(_get_current_user_optional),
        db: Session = Depends(get_db),
    ) -> Profile:
        if not profile:
            raise AuthenticationError()

        permissions = _get_user_permissions(profile, db)
        if permission not in permissions:
            raise PermissionDeniedError(
                f"Permission '{permission}' required"
            )

        return profile

    return _dependency


def get_optional_user():
    """
    Dependency: returns the Profile or None (for public endpoints that
    optionally personalise if the user is logged in).
    Never raises — returns None for anonymous visitors.
    """
    async def _dependency(
        profile: Profile | None = Depends(_get_current_user_optional),
    ) -> Profile | None:
        return profile

    return _dependency


# ===========================
# Typed Annotated shortcuts
# ===========================

# Use these in route signatures for cleaner code:
#   async def me(user: CurrentUser) -> ...:
CurrentUser = Annotated[Profile, Depends(require_authenticated_user())]
AdminUser = Annotated[Profile, Depends(require_admin())]
SuperAdminUser = Annotated[Profile, Depends(require_super_admin())]
OptionalUser = Annotated[Profile | None, Depends(get_optional_user())]
