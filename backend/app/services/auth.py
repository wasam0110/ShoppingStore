"""
Auth service — application-level auth operations.

Supabase Auth handles the actual credential operations (sign-up, sign-in,
password reset, OAuth). This service handles the application layer:
- Profile synchronisation
- Role resolution
- Profile updates
- Account deletion
"""

from __future__ import annotations

import uuid

from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, NotFoundError, PermissionDeniedError
from app.core.logging import get_logger
from app.core.supabase import get_supabase_admin_client
from app.models.auth import Permission, Profile, Role, RolePermission, UserRole
from app.schemas.auth import ProfileWithRoleResponse, UpdateProfileRequest

logger = get_logger(__name__)


class AuthService:
    def __init__(self, db: Session) -> None:
        self.db = db

    # ===========================
    # Profile Operations
    # ===========================

    def get_profile_by_id(self, profile_id: str) -> Profile:
        """Fetch a profile by app ID. Raises NotFoundError if missing."""
        profile = self.db.query(Profile).filter(Profile.id == profile_id).first()
        if not profile:
            raise NotFoundError("Profile", profile_id)
        return profile

    def get_profile_by_supabase_id(self, supabase_user_id: str) -> Profile | None:
        return (
            self.db.query(Profile)
            .filter(Profile.supabase_user_id == supabase_user_id)
            .first()
        )

    def get_profile_response(self, profile: Profile) -> ProfileWithRoleResponse:
        """Build a ProfileWithRoleResponse including resolved role and permissions."""
        role = self._get_primary_role(profile)
        permissions = self._get_permission_names(profile)

        return ProfileWithRoleResponse(
            id=profile.id,
            email=profile.email,
            full_name=profile.full_name,
            avatar_url=profile.avatar_url,
            phone=profile.phone,
            is_active=profile.is_active,
            email_verified=profile.email_verified,
            created_at=profile.created_at,
            updated_at=profile.updated_at,
            role=role,
            permissions=permissions,
        )

    def update_profile(
        self, profile: Profile, data: UpdateProfileRequest
    ) -> Profile:
        """Update mutable profile fields."""
        if data.full_name is not None:
            profile.full_name = data.full_name
        if data.phone is not None:
            profile.phone = data.phone
        if data.avatar_url is not None:
            profile.avatar_url = data.avatar_url

        self.db.commit()
        self.db.refresh(profile)
        return profile

    # ===========================
    # Role Operations
    # ===========================

    def _get_primary_role(self, profile: Profile) -> str:
        """Return the highest-privilege role name for the profile."""
        user_roles = (
            self.db.query(UserRole)
            .join(Role)
            .filter(UserRole.profile_id == profile.id)
            .all()
        )
        role_names = {ur.role.name for ur in user_roles if ur.role}

        # Priority order
        for r in ("super_admin", "admin", "customer"):
            if r in role_names:
                return r
        return "customer"

    def _get_permission_names(self, profile: Profile) -> list[str]:
        """Get all permissions for the profile via their roles."""
        role_names = [
            ur.role.name
            for ur in self.db.query(UserRole)
            .join(Role)
            .filter(UserRole.profile_id == profile.id)
            .all()
            if ur.role
        ]
        if not role_names:
            return []

        perms = (
            self.db.query(Permission.name)
            .join(RolePermission)
            .join(Role)
            .filter(Role.name.in_(role_names))
            .all()
        )
        return sorted({p.name for p in perms})

    def assign_role(
        self,
        profile: Profile,
        role_name: str,
        actor: Profile,
    ) -> None:
        """
        Assign a role to a profile.
        Only super_admin can assign admin/super_admin roles.
        """
        actor_role = self._get_primary_role(actor)

        if role_name in ("admin", "super_admin") and actor_role != "super_admin":
            raise PermissionDeniedError(
                "Only super admins can assign admin roles"
            )

        role = self.db.query(Role).filter(Role.name == role_name).first()
        if not role:
            raise NotFoundError("Role", role_name)

        # Check if already assigned
        existing = (
            self.db.query(UserRole)
            .filter(
                UserRole.profile_id == profile.id,
                UserRole.role_id == role.id,
            )
            .first()
        )
        if existing:
            raise ConflictError(f"Role '{role_name}' already assigned", "ROLE_ALREADY_ASSIGNED")

        user_role = UserRole(
            id=str(uuid.uuid4()),
            profile_id=profile.id,
            role_id=role.id,
        )
        self.db.add(user_role)
        self.db.commit()
        logger.info(f"Assigned role '{role_name}' to profile {profile.id} by {actor.id}")

    def remove_role(
        self,
        profile: Profile,
        role_name: str,
        actor: Profile,
    ) -> None:
        """Remove a role from a profile."""
        actor_role = self._get_primary_role(actor)

        if role_name in ("admin", "super_admin") and actor_role != "super_admin":
            raise PermissionDeniedError(
                "Only super admins can remove admin roles"
            )

        role = self.db.query(Role).filter(Role.name == role_name).first()
        if not role:
            raise NotFoundError("Role", role_name)

        user_role = (
            self.db.query(UserRole)
            .filter(
                UserRole.profile_id == profile.id,
                UserRole.role_id == role.id,
            )
            .first()
        )
        if not user_role:
            raise NotFoundError("User role assignment")

        self.db.delete(user_role)
        self.db.commit()

    # ===========================
    # Admin: List Profiles
    # ===========================

    def list_profiles(
        self,
        page: int = 1,
        limit: int = 24,
        search: str | None = None,
    ) -> tuple[list[Profile], int]:
        """Admin: list all profiles with optional search."""
        query = self.db.query(Profile)

        if search:
            like = f"%{search}%"
            query = query.filter(
                Profile.email.ilike(like) | Profile.full_name.ilike(like)
            )

        total = query.count()
        profiles = (
            query.order_by(Profile.created_at.desc())
            .offset((page - 1) * limit)
            .limit(limit)
            .all()
        )
        return profiles, total

    def suspend_profile(self, profile: Profile, actor: Profile) -> Profile:
        """Admin: disable a profile."""
        profile.is_active = False
        self.db.commit()
        self.db.refresh(profile)
        logger.info(f"Profile {profile.id} suspended by {actor.id}")
        return profile
