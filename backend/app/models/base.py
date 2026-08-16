"""
Shared SQLAlchemy base mixins.
All models inherit from these to get consistent UUID PKs, timestamps, etc.
"""

import uuid
from datetime import datetime, timezone

from sqlalchemy import DateTime, String, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base  # noqa: F401 — re-export for convenience


def _uuid() -> str:
    return str(uuid.uuid4())


def _now() -> datetime:
    return datetime.now(timezone.utc)


class UUIDMixin:
    """UUID primary key."""

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=_uuid,
        index=True,
    )


class TimestampMixin:
    """created_at / updated_at timestamps, auto-managed."""

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=_now,
        server_default=func.now(),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=_now,
        onupdate=_now,
        server_default=func.now(),
        nullable=False,
    )


class BaseModel(UUIDMixin, TimestampMixin):
    """
    Concrete base for all application models.
    Provides UUID PK + timestamps.
    Not itself a mapped class — subclasses must inherit from Base too.
    """

    __abstract__ = True
