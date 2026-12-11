"""Slice 1.2 authentication primitives and generic login error contract."""

from __future__ import annotations

import uuid
from dataclasses import dataclass

from sqlalchemy import Connection, text

from app.core.security import DUMMY_ARGON2ID_HASH, verify_password
from app.db.session import set_tenant_context


class InvalidCredentialsError(Exception):
    """Generic credential error exposing identical code/message across all failure causes."""

    code = "INVALID_CREDENTIALS"

    def __init__(self) -> None:
        super().__init__("Invalid credentials.")


@dataclass(frozen=True)
class AuthenticatedIdentity:
    """Verified user identity returned upon successful credential check."""

    user_id: uuid.UUID
    tenant_id: uuid.UUID
    email: str
    full_name: str


def verify_tenant_login_credentials(
    conn: Connection,
    *,
    tenant_slug: str,
    email: str,
    password: str,
) -> AuthenticatedIdentity:
    """Validate tenant slug, active user, and Argon2id password with generic error output.

    Full HTTP /api/v1/auth/login (JWT, refresh cookie rotation, CSRF, rate limit) ships in Slice 1.3.
    """
    normalized_slug = tenant_slug.strip().lower()
    normalized_email = email.strip().lower()

    tenant = conn.execute(
        text("SELECT id, status FROM tenants WHERE slug = :slug"),
        {"slug": normalized_slug},
    ).mappings().first()

    if not tenant or tenant["status"] != "active":
        verify_password(password, DUMMY_ARGON2ID_HASH)
        raise InvalidCredentialsError()

    tenant_id: uuid.UUID = tenant["id"]
    set_tenant_context(conn, tenant_id)

    user = conn.execute(
        text(
            """
            SELECT id, email, full_name, password_hash
            FROM users
            WHERE lower(email) = :email
              AND deleted_at IS NULL
            """
        ),
        {"email": normalized_email},
    ).mappings().first()

    if not user:
        verify_password(password, DUMMY_ARGON2ID_HASH)
        raise InvalidCredentialsError()

    if not verify_password(password, user["password_hash"]):
        raise InvalidCredentialsError()

    return AuthenticatedIdentity(
        user_id=user["id"],
        tenant_id=tenant_id,
        email=user["email"],
        full_name=user["full_name"],
    )
