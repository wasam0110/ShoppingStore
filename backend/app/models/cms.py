"""
CMS, audit log, analytics, and store settings models.

pages              — static content pages (about, privacy, terms, …)
homepage_sections  — CMS-driven homepage blocks (hero, featured, editorial, …)
banners            — promotional banners
faqs               — FAQ entries
size_guides        — per-category or per-product size guides
audit_logs         — admin action audit trail
security_events    — auth/security event log
analytics_events   — storefront event tracking
store_settings     — key/value store for configurable settings
"""

from __future__ import annotations

from sqlalchemy import Boolean, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.base import BaseModel


# ===========================
# CMS
# ===========================

class Page(Base, BaseModel):
    """Static content page (About, Privacy Policy, Terms, etc.)."""

    __tablename__ = "pages"

    title: Mapped[str] = mapped_column(String(255), nullable=False)
    slug: Mapped[str] = mapped_column(String(300), unique=True, nullable=False, index=True)
    content: Mapped[str] = mapped_column(Text, nullable=False, comment="Rich HTML content")
    is_published: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    seo_title: Mapped[str | None] = mapped_column(String(200), nullable=True)
    seo_description: Mapped[str | None] = mapped_column(String(500), nullable=True)


class HomepageSection(Base, BaseModel):
    """
    A single CMS-managed block on the homepage.
    Allows non-technical admins to update hero, banners, featured products, etc.
    without a code deployment.
    """

    __tablename__ = "homepage_sections"

    type: Mapped[str] = mapped_column(
        String(50), nullable=False,
        comment="hero|featured_collection|new_arrivals|editorial|banner|newsletter"
    )
    title: Mapped[str | None] = mapped_column(String(255), nullable=True)
    subtitle: Mapped[str | None] = mapped_column(String(500), nullable=True)
    body: Mapped[str | None] = mapped_column(Text, nullable=True)
    image_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    mobile_image_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    link_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    link_text: Mapped[str | None] = mapped_column(String(100), nullable=True)
    collection_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    position: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    data: Mapped[str | None] = mapped_column(
        Text, nullable=True, comment="JSON blob for flexible section data"
    )


class Banner(Base, BaseModel):
    """Promotional banner (announcement bar, interstitial, etc.)."""

    __tablename__ = "banners"

    title: Mapped[str] = mapped_column(String(255), nullable=False)
    message: Mapped[str] = mapped_column(String(500), nullable=False)
    link_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    link_text: Mapped[str | None] = mapped_column(String(100), nullable=True)
    background_color: Mapped[str | None] = mapped_column(String(7), nullable=True)
    text_color: Mapped[str | None] = mapped_column(String(7), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    position: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    starts_at: Mapped[str | None] = mapped_column(String(30), nullable=True)
    expires_at: Mapped[str | None] = mapped_column(String(30), nullable=True)


class FAQ(Base, BaseModel):
    """FAQ entry."""

    __tablename__ = "faqs"

    question: Mapped[str] = mapped_column(String(500), nullable=False)
    answer: Mapped[str] = mapped_column(Text, nullable=False)
    category: Mapped[str | None] = mapped_column(String(100), nullable=True, index=True)
    position: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class SizeGuide(Base, BaseModel):
    """Size guide — can be linked to a category or product."""

    __tablename__ = "size_guides"

    name: Mapped[str] = mapped_column(String(100), nullable=False)
    slug: Mapped[str] = mapped_column(String(120), unique=True, nullable=False, index=True)
    content: Mapped[str] = mapped_column(Text, nullable=False, comment="HTML table or JSON")
    category_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("categories.id", ondelete="SET NULL"), nullable=True, index=True
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


# ===========================
# Audit & Security
# ===========================

class AuditLog(Base, BaseModel):
    """
    Immutable admin action log.
    Never delete or modify rows — append-only.
    """

    __tablename__ = "audit_logs"

    actor_id: Mapped[str | None] = mapped_column(
        String(36), nullable=True, index=True, comment="profile_id of the admin who acted"
    )
    actor_email: Mapped[str | None] = mapped_column(String(255), nullable=True)
    action: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    resource: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    resource_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    details: Mapped[str | None] = mapped_column(
        Text, nullable=True, comment="JSON payload of what changed"
    )
    ip_address: Mapped[str | None] = mapped_column(String(45), nullable=True)
    user_agent: Mapped[str | None] = mapped_column(String(500), nullable=True)
    request_id: Mapped[str | None] = mapped_column(String(36), nullable=True)


class SecurityEvent(Base, BaseModel):
    """Security-relevant event log (login, password reset, MFA, suspicious activity)."""

    __tablename__ = "security_events"

    profile_id: Mapped[str | None] = mapped_column(
        String(36), nullable=True, index=True
    )
    event_type: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    description: Mapped[str | None] = mapped_column(String(500), nullable=True)
    ip_address: Mapped[str | None] = mapped_column(String(45), nullable=True)
    user_agent: Mapped[str | None] = mapped_column(String(500), nullable=True)
    success: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    details: Mapped[str | None] = mapped_column(Text, nullable=True, comment="JSON")


# ===========================
# Analytics
# ===========================

class AnalyticsEvent(Base, BaseModel):
    """
    Storefront event for analytics.
    Never record passwords, tokens, card data, or PII beyond profile_id.
    """

    __tablename__ = "analytics_events"

    profile_id: Mapped[str | None] = mapped_column(
        String(36), nullable=True, index=True, comment="NULL for anonymous visitors"
    )
    session_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    event_type: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    page_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    referrer: Mapped[str | None] = mapped_column(String(500), nullable=True)

    # Resource context
    product_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    order_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    search_query: Mapped[str | None] = mapped_column(String(500), nullable=True)

    details: Mapped[str | None] = mapped_column(
        Text, nullable=True, comment="JSON — additional event-specific data"
    )
    ip_address: Mapped[str | None] = mapped_column(String(45), nullable=True)
    user_agent: Mapped[str | None] = mapped_column(String(500), nullable=True)


# ===========================
# Store Settings
# ===========================

class StoreSetting(Base, BaseModel):
    """
    Key/value store for configurable settings.
    Examples: store_name, currency, contact_email, tax rates.
    """

    __tablename__ = "store_settings"

    key: Mapped[str] = mapped_column(String(100), unique=True, nullable=False, index=True)
    value: Mapped[str | None] = mapped_column(Text, nullable=True)
    description: Mapped[str | None] = mapped_column(String(255), nullable=True)
    is_public: Mapped[bool] = mapped_column(
        Boolean, default=False, nullable=False,
        comment="If true, this setting can be returned to the frontend"
    )


class TaxRate(Base, BaseModel):
    """
    Configurable tax rate by country/state.
    Not hardcoded — admin must configure for each jurisdiction.
    """

    __tablename__ = "tax_rates"

    country: Mapped[str] = mapped_column(String(2), nullable=False, index=True)
    state: Mapped[str | None] = mapped_column(String(100), nullable=True)
    rate: Mapped[str] = mapped_column(String(10), nullable=False, comment="Decimal percentage, e.g. 0.08")
    tax_type: Mapped[str] = mapped_column(
        String(50), default="sales_tax", nullable=False,
        comment="sales_tax | vat | gst"
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    effective_date: Mapped[str | None] = mapped_column(String(10), nullable=True, comment="ISO date")
