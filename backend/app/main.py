"""
Fashion Store API — FastAPI application factory.

Single-brand clothing e-commerce platform.
No marketplace, no multi-tenancy, no third-party sellers.
"""

import sentry_sdk
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.core.config import settings
from app.core.exception_handlers import (
    app_exception_handler,
    http_exception_handler,
    unhandled_exception_handler,
    validation_exception_handler,
)
from app.core.exceptions import AppException
from app.core.logging import configure_logging, get_logger
from app.middleware.security import (
    RequestIDMiddleware,
    RequestLoggingMiddleware,
    SecurityHeadersMiddleware,
)
from app.routers import health, auth as auth_router

logger = get_logger(__name__)


def _configure_sentry() -> None:
    """Initialize Sentry error monitoring if DSN is configured."""
    if not settings.sentry_dsn:
        return

    sentry_sdk.init(
        dsn=settings.sentry_dsn,
        environment=settings.environment,
        release=settings.app_version,
        traces_sample_rate=0.1 if settings.is_production else 0.0,
        send_default_pii=False,  # Never send PII to Sentry
    )
    logger.info("Sentry initialized")


def create_app() -> FastAPI:
    """
    Create and configure the FastAPI application.
    Called once at startup.
    """
    configure_logging()
    _configure_sentry()

    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description="Single-brand clothing e-commerce API",
        docs_url="/docs" if not settings.is_production else None,
        redoc_url="/redoc" if not settings.is_production else None,
        openapi_url="/openapi.json" if not settings.is_production else None,
    )

    # ===========================
    # Middleware (order matters — last added = outermost)
    # ===========================
    app.add_middleware(RequestLoggingMiddleware)
    app.add_middleware(SecurityHeadersMiddleware)
    app.add_middleware(RequestIDMiddleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["*"],
        expose_headers=["X-Request-ID", "X-Response-Time"],
    )

    # ===========================
    # Exception Handlers
    # ===========================
    app.add_exception_handler(AppException, app_exception_handler)
    app.add_exception_handler(StarletteHTTPException, http_exception_handler)
    app.add_exception_handler(RequestValidationError, validation_exception_handler)
    app.add_exception_handler(Exception, unhandled_exception_handler)

    # ===========================
    # Routers
    # ===========================
    # Health checks (no prefix)
    app.include_router(health.router)

    # API v1 routers
    app.include_router(auth_router.router, prefix=settings.api_v1_prefix)

    from app.routers import products as products_router
    app.include_router(products_router.router, prefix=settings.api_v1_prefix)

    from app.routers import cart as cart_router
    app.include_router(cart_router.router, prefix=settings.api_v1_prefix)

    from app.routers import orders as orders_router
    app.include_router(orders_router.router, prefix=settings.api_v1_prefix)

    from app.routers import content as content_router
    app.include_router(content_router.router, prefix=settings.api_v1_prefix)


    # ===========================
    # Startup / Shutdown Events
    # ===========================
    @app.on_event("startup")
    async def on_startup() -> None:
        logger.info(
            f"Starting {settings.app_name} v{settings.app_version} "
            f"[{settings.environment}]"
        )

        # Verify database connection
        from app.core.database import check_database_connection
        if check_database_connection():
            logger.info("Database connection verified")
        else:
            logger.warning(
                "Database not reachable at startup — "
                "check DATABASE_URL configuration"
            )

        # Initialize Redis
        from app.core.redis import get_redis_client
        redis = get_redis_client()
        if redis:
            logger.info("Redis connection verified")
        else:
            logger.warning("Redis not available — cache and rate limiting disabled")

    @app.on_event("shutdown")
    async def on_shutdown() -> None:
        logger.info("Shutting down Fashion Store API")

    logger.info("Fashion Store API application created")
    return app


# Create the application instance
app = create_app()
