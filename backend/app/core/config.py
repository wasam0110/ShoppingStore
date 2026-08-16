"""
Application configuration using Pydantic Settings.
All configuration comes from environment variables.
Never hardcode secrets.
"""

from functools import lru_cache
from typing import Literal

from pydantic import AnyHttpUrl, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ===========================
    # Application
    # ===========================
    environment: Literal["development", "staging", "production"] = "development"
    debug: bool = False
    app_name: str = "Fashion Store API"
    app_version: str = "1.0.0"
    api_v1_prefix: str = "/api/v1"
    secret_key: str = "change-me-in-production-at-least-32-chars"

    # ===========================
    # Database
    # ===========================
    database_url: str = ""

    @field_validator("database_url")
    @classmethod
    def validate_database_url(cls, v: str) -> str:
        if not v:
            return v
        # SQLAlchemy 2.x requires postgresql:// not postgres://
        if v.startswith("postgres://"):
            return v.replace("postgres://", "postgresql://", 1)
        return v

    database_pool_size: int = 10
    database_max_overflow: int = 20
    database_pool_timeout: int = 30
    database_pool_recycle: int = 3600

    # ===========================
    # Supabase
    # ===========================
    supabase_url: str = ""
    supabase_anon_key: str = ""
    supabase_service_role_key: str = ""

    # ===========================
    # CORS
    # ===========================
    frontend_url: str = "http://localhost:5173"
    cors_origins: str = "http://localhost:5173,http://localhost:3000"

    @property
    def cors_origins_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    # ===========================
    # Redis
    # ===========================
    redis_url: str = "redis://localhost:6379/0"
    cache_ttl_seconds: int = 300  # 5 minutes default

    # ===========================
    # Payment (Stripe)
    # ===========================
    stripe_secret_key: str = ""
    stripe_webhook_secret: str = ""
    stripe_publishable_key: str = ""

    # ===========================
    # Email
    # ===========================
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    smtp_from: str = "noreply@fashionstore.com"
    smtp_tls: bool = True

    # ===========================
    # Storage
    # ===========================
    storage_max_file_size_mb: int = 10

    @property
    def storage_max_file_size_bytes(self) -> int:
        return self.storage_max_file_size_mb * 1024 * 1024

    # ===========================
    # Monitoring
    # ===========================
    sentry_dsn: str = ""

    # ===========================
    # Rate Limiting
    # ===========================
    rate_limit_requests: int = 100
    rate_limit_period_seconds: int = 60
    rate_limit_auth_requests: int = 10
    rate_limit_auth_period_seconds: int = 60

    # ===========================
    # Pagination
    # ===========================
    default_page_size: int = 24
    max_page_size: int = 100

    # ===========================
    # Computed
    # ===========================
    @property
    def is_production(self) -> bool:
        return self.environment == "production"

    @property
    def is_development(self) -> bool:
        return self.environment == "development"


@lru_cache
def get_settings() -> Settings:
    """
    Return cached settings instance.
    Use this as a FastAPI dependency.
    """
    return Settings()


# Module-level settings instance for non-dependency usage
settings = get_settings()
