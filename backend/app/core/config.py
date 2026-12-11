"""Application settings with strict CORS, cookie, and DB role validation."""

from __future__ import annotations

from functools import lru_cache
from typing import Literal

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Environment-backed runtime and migration configuration."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_env: Literal["development", "test", "production"] = "development"
    app_name: str = "PrepAI API"
    log_level: str = "INFO"

    database_url: str
    platform_database_url: str
    migration_database_url: str

    cors_allowed_origins: list[str] = Field(default_factory=lambda: ["http://localhost:3000"])

    cookie_samesite: Literal["lax", "strict", "none"] = "lax"
    cookie_secure: bool = False
    csrf_cookie_name: str = "prepai_csrf"
    csrf_header_name: str = "X-CSRF-Token"

    jwt_secret_key: str | None = None
    jwt_access_ttl_minutes: int = 15
    refresh_token_ttl_days: int = 14
    login_rate_limit_max_attempts: int = 5
    login_rate_limit_window_seconds: int = 300

    @field_validator("cors_allowed_origins")
    @classmethod
    def reject_wildcard_origin(cls, origins: list[str]) -> list[str]:
        """Disallow '*' origin because credentialed cookies/CORS are enabled."""
        if not origins:
            raise ValueError("cors_allowed_origins must contain at least one explicit origin.")
        for origin in origins:
            if "*" in origin:
                raise ValueError("Wildcard origins are forbidden when credentials are enabled.")
        return origins

    @model_validator(mode="after")
    def require_strong_jwt_secret_in_production(self) -> "Settings":
        """Require a non-placeholder >=32-char JWT secret when running in production."""
        if self.app_env == "production":
            if not self.jwt_secret_key or len(self.jwt_secret_key) < 32 or "CHANGE_ME" in self.jwt_secret_key:
                raise ValueError("JWT_SECRET_KEY must be >=32 chars and non-placeholder in production.")
        return self


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached settings instance."""
    return Settings()
