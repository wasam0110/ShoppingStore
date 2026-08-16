"""
Supabase client setup.
- anon client: for auth verification (safe to use with user tokens)
- service client: for admin operations (never expose to frontend)

The service role key must NEVER leave the backend.
"""

from functools import lru_cache
from typing import Optional

from app.core.logging import get_logger

logger = get_logger(__name__)

_supabase_client = None
_supabase_admin_client = None


def get_supabase_client():
    """
    Get or create the Supabase anon client.
    Used for verifying user JWT tokens.
    """
    global _supabase_client

    if _supabase_client is not None:
        return _supabase_client

    from app.core.config import settings

    if not settings.supabase_url or not settings.supabase_anon_key:
        logger.warning(
            "Supabase not configured (SUPABASE_URL / SUPABASE_ANON_KEY missing)"
        )
        return None

    try:
        from supabase import create_client
        _supabase_client = create_client(settings.supabase_url, settings.supabase_anon_key)
        logger.info("Supabase anon client initialized")
        return _supabase_client
    except Exception as e:
        logger.error(f"Failed to initialize Supabase client: {e}")
        return None


def get_supabase_admin_client():
    """
    Get or create the Supabase admin (service role) client.
    Used for admin operations that bypass RLS.

    IMPORTANT: This client has full database access.
    Never pass this to the frontend or expose the service role key.
    """
    global _supabase_admin_client

    if _supabase_admin_client is not None:
        return _supabase_admin_client

    from app.core.config import settings

    if not settings.supabase_url or not settings.supabase_service_role_key:
        logger.warning(
            "Supabase admin client not configured "
            "(SUPABASE_URL / SUPABASE_SERVICE_ROLE_KEY missing)"
        )
        return None

    try:
        from supabase import create_client
        _supabase_admin_client = create_client(
            settings.supabase_url,
            settings.supabase_service_role_key,
        )
        logger.info("Supabase admin client initialized")
        return _supabase_admin_client
    except Exception as e:
        logger.error(f"Failed to initialize Supabase admin client: {e}")
        return None
