"""
Redis client setup with graceful fallback.
Redis is optional — the app degrades gracefully if Redis is unavailable.
Used for: rate limiting, caching, session data, background job queues.
"""

from typing import Optional

from app.core.logging import get_logger

logger = get_logger(__name__)

_redis_client = None


def get_redis_client():
    """
    Get or create the Redis client.
    Returns None if Redis is not configured or unavailable.
    Callers must handle None gracefully.
    """
    global _redis_client

    if _redis_client is not None:
        return _redis_client

    from app.core.config import settings

    if not settings.redis_url:
        logger.warning("REDIS_URL not configured — Redis features disabled")
        return None

    try:
        import redis

        client = redis.from_url(
            settings.redis_url,
            decode_responses=True,
            socket_connect_timeout=5,
            socket_timeout=5,
            retry_on_timeout=True,
            health_check_interval=30,
        )
        # Test connection
        client.ping()
        _redis_client = client
        logger.info("Redis client initialized successfully")
        return _redis_client

    except Exception as e:
        logger.warning(f"Redis unavailable: {e} — Redis features disabled")
        return None


def check_redis_connection() -> bool:
    """Check Redis health. Used for health check endpoint."""
    client = get_redis_client()
    if client is None:
        return False
    try:
        client.ping()
        return True
    except Exception:
        return False


def reset_redis_client() -> None:
    """Reset the Redis client — used in tests."""
    global _redis_client
    _redis_client = None
