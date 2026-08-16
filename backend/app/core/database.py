"""
SQLAlchemy 2.x database setup with connection pooling.
Uses async-compatible patterns with synchronous sessions for simplicity.
PostgreSQL via Supabase.
"""

from typing import Generator

from sqlalchemy import create_engine, event, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)


class Base(DeclarativeBase):
    """Base class for all SQLAlchemy models."""
    pass


def _build_engine_kwargs() -> dict:
    """Build engine kwargs based on environment."""
    kwargs: dict = {
        "pool_pre_ping": True,  # Verify connections before use
        "pool_recycle": settings.database_pool_recycle,
    }

    if settings.database_url and not settings.database_url.startswith("sqlite"):
        kwargs.update({
            "pool_size": settings.database_pool_size,
            "max_overflow": settings.database_max_overflow,
            "pool_timeout": settings.database_pool_timeout,
        })

    return kwargs


def create_db_engine():
    """Create SQLAlchemy engine. Returns None if no DATABASE_URL configured."""
    if not settings.database_url:
        logger.warning("DATABASE_URL not configured — database features unavailable")
        return None

    try:
        engine = create_engine(
            settings.database_url,
            **_build_engine_kwargs(),
            echo=settings.debug and settings.is_development,
        )

        @event.listens_for(engine, "connect")
        def set_pg_options(dbapi_connection, connection_record):
            """Set PostgreSQL-specific options on connect."""
            pass  # Add PG options here if needed

        logger.info("Database engine created successfully")
        return engine

    except Exception as e:
        logger.error(f"Failed to create database engine: {e}")
        return None


# Create engine at module level
engine = create_db_engine()

# Session factory
SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
    expire_on_commit=False,
)


def get_db() -> Generator[Session, None, None]:
    """
    FastAPI dependency that provides a database session.
    Ensures the session is closed after the request.
    """
    if engine is None:
        raise RuntimeError(
            "Database not configured. Set DATABASE_URL environment variable."
        )

    db = SessionLocal()
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def check_database_connection() -> bool:
    """
    Check if database is reachable.
    Used for health checks.
    """
    if engine is None:
        return False

    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return True
    except Exception as e:
        logger.error(f"Database health check failed: {e}")
        return False
