"""
JWT verification for Supabase Auth tokens.
FastAPI receives a Bearer token from the frontend and verifies it
against the Supabase JWT secret before trusting any user identity.

Never trust user_id, role, or admin=true from the request body.
All identity comes from the verified JWT.
"""

from __future__ import annotations

import os
from typing import Any

import httpx

from app.core.logging import get_logger

logger = get_logger(__name__)

# Cache verified token data briefly to reduce Supabase round-trips
_token_cache: dict[str, dict[str, Any]] = {}


async def verify_supabase_token(token: str) -> dict[str, Any] | None:
    """
    Verify a Supabase JWT access token.

    Returns the decoded token payload (sub, email, role, etc.)
    or None if the token is invalid/expired.

    Uses Supabase's /auth/v1/user endpoint for server-side verification,
    which also handles token expiry and refresh detection.
    """
    from app.core.config import settings

    if not settings.supabase_url or not settings.supabase_anon_key:
        logger.warning("Supabase not configured — cannot verify tokens")
        return None

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(
                f"{settings.supabase_url}/auth/v1/user",
                headers={
                    "Authorization": f"Bearer {token}",
                    "apikey": settings.supabase_anon_key,
                },
            )

        if response.status_code == 200:
            return response.json()

        if response.status_code == 401:
            return None

        logger.warning(
            f"Supabase token verification returned {response.status_code}"
        )
        return None

    except httpx.TimeoutException:
        logger.error("Supabase token verification timed out")
        return None
    except Exception as e:
        logger.error(f"Token verification error: {e}")
        return None


def extract_bearer_token(authorization: str | None) -> str | None:
    """Extract the token from 'Bearer <token>' header value."""
    if not authorization:
        return None
    parts = authorization.split(" ", 1)
    if len(parts) != 2 or parts[0].lower() != "bearer":
        return None
    return parts[1].strip() or None
