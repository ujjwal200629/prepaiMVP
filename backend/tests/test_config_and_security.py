"""Slice 1.1 TDD tests for config validation, CORS, security headers, and health endpoint."""

from __future__ import annotations

import json
import logging

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.core.config import Settings, get_settings
from app.main import create_app


def test_settings_rejects_wildcard_cors_with_credentials() -> None:
    """Strict CORS must reject wildcard '*' when credentials are allowed."""
    with pytest.raises(ValidationError):
        Settings(
            app_env="development",
            database_url="postgresql+psycopg://prepai_app:pw@127.0.0.1:5433/prepai_test",
            platform_database_url="postgresql+psycopg://prepai_platform:pw@127.0.0.1:5433/prepai_test",
            migration_database_url="postgresql+psycopg://prepai_migrator:pw@127.0.0.1:5433/prepai_test",
            cors_allowed_origins=["*"],
        )


def test_settings_rejects_missing_jwt_secret_in_production() -> None:
    """Production config must fail fast when JWT_SECRET_KEY is missing or weak."""
    with pytest.raises(ValidationError):
        Settings(
            app_env="production",
            database_url="postgresql+psycopg://prepai_app:pw@127.0.0.1:5433/prepai_test",
            platform_database_url="postgresql+psycopg://prepai_platform:pw@127.0.0.1:5433/prepai_test",
            migration_database_url="postgresql+psycopg://prepai_migrator:pw@127.0.0.1:5433/prepai_test",
            jwt_secret_key=None,
        )


def test_settings_defaults_enforce_samesite_lax_and_rate_limit_bounds() -> None:
    """Auth security settings must expose SameSite=Lax, CSRF, and login rate-limit defaults."""
    settings = Settings(
        app_env="test",
        database_url="postgresql+psycopg://prepai_app:pw@127.0.0.1:5433/prepai_test",
        platform_database_url="postgresql+psycopg://prepai_platform:pw@127.0.0.1:5433/prepai_test",
        migration_database_url="postgresql+psycopg://prepai_migrator:pw@127.0.0.1:5433/prepai_test",
    )
    assert settings.cookie_samesite == "lax"
    assert settings.csrf_cookie_name == "prepai_csrf"
    assert settings.login_rate_limit_max_attempts == 5
    assert settings.login_rate_limit_window_seconds == 300
    assert settings.cors_allowed_origins == ["http://localhost:3000"]


@pytest.mark.parametrize("env_name", ["test", "production"])
def test_health_endpoint_returns_minimal_status_outside_development(
    env_name: str,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Outside development, /api/v1/health must return only minimal status with no internals."""
    base = get_settings()
    settings = base.model_copy(update={"app_env": env_name})
    app = create_app(settings=settings)
    caplog.set_level(logging.INFO, logger="prepai.http")

    with TestClient(app) as client:
        response = client.get(
            "/api/v1/health",
            headers={"Origin": "http://localhost:3000"},
        )

    assert response.status_code == 200
    body = response.json()
    assert body == {"status": "ok"}
    assert "db_role" not in body
    assert "db_connected" not in body
    assert "pgvector_status" not in body
    assert "outbox_worker_status" not in body

    req_id = response.headers["X-Request-ID"]
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["X-Frame-Options"] == "DENY"
    assert response.headers["Referrer-Policy"] == "strict-origin-when-cross-origin"
    assert response.headers["Access-Control-Allow-Origin"] == "http://localhost:3000"
    assert response.headers["Access-Control-Allow-Credentials"] == "true"

    http_records = [rec for rec in caplog.records if rec.name == "prepai.http"]
    assert any(
        json.loads(rec.getMessage()).get("request_id") == req_id
        for rec in http_records
    )


def test_health_endpoint_returns_diagnostics_in_development(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """In development, /api/v1/health returns DB role and deferred subsystem indicators."""
    base = get_settings()
    settings = base.model_copy(update={"app_env": "development"})
    app = create_app(settings=settings)
    caplog.set_level(logging.INFO, logger="prepai.http")

    with TestClient(app) as client:
        response = client.get(
            "/api/v1/health",
            headers={"Origin": "http://localhost:3000"},
        )

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["db_connected"] is True
    assert body["db_role"] == "prepai_app"
    assert body["pgvector_status"] == "deferred_phase_2"
    assert body["outbox_worker_status"] == "deferred"
    assert body["request_id"] == response.headers["X-Request-ID"]


def test_cors_blocks_unlisted_origin() -> None:
    """Requests from unlisted origins must not receive Access-Control-Allow-Origin."""
    app = create_app()
    with TestClient(app) as client:
        response = client.get(
            "/api/v1/health",
            headers={"Origin": "https://evil.example.com"},
        )
    assert response.status_code == 200
    assert "Access-Control-Allow-Origin" not in response.headers
