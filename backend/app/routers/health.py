"""
Health check endpoints.
Used by Railway, load balancers, and monitoring systems.

GET /health        — basic health info
GET /health/live   — liveness probe (is the process running?)
GET /health/ready  — readiness probe (is the app ready to serve traffic?)
"""

from datetime import datetime, timezone

from fastapi import APIRouter

from app.core.config import settings
from app.core.database import check_database_connection
from app.core.redis import check_redis_connection

router = APIRouter(tags=["health"])


@router.get("/health")
async def health() -> dict:
    """Full health status including dependencies."""
    db_ok = check_database_connection()
    redis_ok = check_redis_connection()

    status = "healthy" if db_ok else "degraded"

    return {
        "status": status,
        "app": settings.app_name,
        "version": settings.app_version,
        "environment": settings.environment,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "dependencies": {
            "database": "ok" if db_ok else "unavailable",
            "redis": "ok" if redis_ok else "unavailable",
        },
    }


@router.get("/health/live")
async def liveness() -> dict:
    """
    Liveness probe.
    Returns 200 if the process is alive (always, unless crashed).
    """
    return {"status": "alive", "timestamp": datetime.now(timezone.utc).isoformat()}


@router.get("/health/ready")
async def readiness() -> dict:
    """
    Readiness probe.
    Returns 200 if the app is ready to serve traffic (database reachable).
    Returns 503 if not ready.
    """
    from fastapi import HTTPException

    db_ok = check_database_connection()

    if not db_ok:
        raise HTTPException(
            status_code=503,
            detail="Service not ready — database unavailable",
        )

    return {
        "status": "ready",
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
