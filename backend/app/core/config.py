"""Application settings with strict CORS, cookie, JWT iss/aud, proxy-trust, and MFA flags."""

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
    trust_proxy_headers: bool = False

    cookie_samesite: Literal["lax", "strict", "none"] = "lax"
    cookie_secure: bool = False
    cookie_domain: str | None = None
    refresh_cookie_name: str = "prepai_refresh"
    csrf_cookie_name: str = "prepai_csrf"
    csrf_header_name: str = "X-CSRF-Token"

    jwt_secret_key: str | None = None
    jwt_issuer: str = "prepai-api"
    jwt_audience: str = "prepai-clients"
    jwt_access_ttl_minutes: int = 15
    refresh_token_ttl_days: int = 14
    refresh_grace_window_seconds: int = 10
    super_admin_access_ttl_minutes: int = 10
    super_admin_refresh_ttl_hours: int = 8
    allow_super_admin_login_without_mfa_in_prod: bool = False

    otp_active_kid: str = "k1"
    otp_hmac_keys: dict[str, str] = Field(default_factory=dict)
    otp_ttl_minutes: int = 10
    otp_max_attempts: int = 5
    invite_ttl_hours: int = 72

    login_rate_limit_max_attempts: int = 5
    login_rate_limit_window_seconds: int = 300
    platform_login_rate_limit_max_attempts: int = 3
    platform_login_rate_limit_window_seconds: int = 900
    audit_failed_login_max_per_window: int = 5
    audit_failed_login_window_seconds: int = 60

    demo_mode: bool = False
    diagnostic_retake_cooldown_days: int = 14
    learning_check_max_attempts: int = 3
    learning_check_required_items: int = 2
    learning_check_retry_cooldown_minutes: int = 1440
    university_email_assignment_rate_limit: int = 20
    university_email_assignment_window_seconds: int = 3600
    admin_invite_rate_limit_max_requests: int = 20
    admin_invite_rate_limit_window_seconds: int = 3600

    @property
    def effective_cookie_secure(self) -> bool:
        """Always require Secure cookies outside local development."""
        return True if self.app_env != "development" else self.cookie_secure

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
    def validate_production_keys(self) -> "Settings":
        """Enforce strong, separate JWT and OTP HMAC keys in production."""
        if self.app_env == "production":
            if (
                not self.jwt_secret_key
                or len(self.jwt_secret_key) < 32
                or "CHANGE_ME" in self.jwt_secret_key
            ):
                raise ValueError(
                    "JWT_SECRET_KEY must be >=32 chars and non-placeholder in production."
                )

            active_otp_key = self.otp_hmac_keys.get(self.otp_active_kid)
            if (
                not active_otp_key
                or len(active_otp_key) < 32
                or "CHANGE_ME" in active_otp_key
            ):
                raise ValueError(
                    "OTP_HMAC_KEYS[OTP_ACTIVE_KID] must be >=32 chars and non-placeholder in production."
                )

        if self.jwt_secret_key and any(k == self.jwt_secret_key for k in self.otp_hmac_keys.values()):
            raise ValueError("OTP_HMAC_KEYS must be strictly separate from JWT_SECRET_KEY.")

        return self


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached settings instance."""
    return Settings()
