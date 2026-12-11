"""Slice 1.1 TDD tests for config validation, CORS, security headers, and health endpoint."""

from __future__ import annotations

import json
import logging

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.core.config import Settings
from app.main import create_app


def test_settings_rejects_wildcard_cors_with_credentials() -> None:
    """Strict CORS must reject wildcard '*' when credentials are allowed."""
    with pytest.raises(ValidationError):
        Settings(
            app_env="development",
            database_url="postgresql+psycopg://prepai_app:pw@127.0.0.1:5433/prepai_test",
            migration_database_url="postgresql+psycopg://prepai_migrator:pw@127.0.0.1:5433/prepai_test",
            cors_allowed_origins=["*"],
        )


def test_settings_defaults_enforce_samesite_lax_and_rate_limit_bounds() -> None:
    """Auth security settings must expose SameSite=Lax, CSRF, and login rate-limit defaults."""
    settings = Settings(
        app_env="test",
        database_url="postgresql+psycopg://prepai_app:pw@127.0.0.1:5433/prepai_test",
        migration_database_url="postgresql+psycopg://prepai_migrator:pw@127.0.0.1:5433/prepai_test",
    )
    assert settings.cookie_samesite == "lax"
    assert settings.csrf_cookie_name == "prepai_csrf"
    assert settings.login_rate_limit_max_attempts == 5
    assert settings.login_rate_limit_window_seconds == 300
    assert settings.cors_allowed_origins == ["http://localhost:3000"]


def test_health_endpoint_returns_app_role_headers_and_request_id(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Health endpoint must respond with prepai_app DB identity, security headers, and JSON logs."""
    app = create_app()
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

    # Security & strict CORS headers
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["X-Frame-Options"] == "DENY"
    assert response.headers["Referrer-Policy"] == "strict-origin-when-cross-origin"
    assert response.headers["Access-Control-Allow-Origin"] == "http://localhost:3000"
    assert response.headers["Access-Control-Allow-Credentials"] == "true"

    # Structured JSON log emitted for request
    http_records = [rec for rec in caplog.records if rec.name == "prepai.http"]
    assert any(
        json.loads(rec.getMessage()).get("request_id") == body["request_id"]
        for rec in http_records
    )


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
