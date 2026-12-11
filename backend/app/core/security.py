"""Argon2id passwords, pinned HS256 JWTs, refresh token HMACs, and kid-rotated OTP HMACs."""

from __future__ import annotations

import hashlib
import hmac
import secrets
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any

import jwt
from jwt import InvalidTokenError
from pwdlib import PasswordHash
from pwdlib.exceptions import UnknownHashError
from pwdlib.hashers.argon2 import Argon2Hasher


_PASSWORD_HASHER = PasswordHash((Argon2Hasher(),))
ALLOWED_JWT_ALGORITHMS = ["HS256"]


def hash_password(plain_password: str) -> str:
    """Hash a non-empty password strictly using Argon2id."""
    if not plain_password:
        raise ValueError("Password must not be empty.")
    return _PASSWORD_HASHER.hash(plain_password)


def verify_password(plain_password: str, password_hash: str) -> bool:
    """Verify a password strictly against an Argon2id PHC hash."""
    if not plain_password or not password_hash or not password_hash.startswith("$argon2id$"):
        return False
    try:
        return _PASSWORD_HASHER.verify(plain_password, password_hash)
    except UnknownHashError:
        return False


DUMMY_ARGON2ID_HASH: str = hash_password("prepai-timing-equalizer-never-accepted")


def generate_otp_code() -> str:
    """Generate a cryptographically random 6-digit verification code."""
    return f"{secrets.randbelow(1_000_000):06d}"


def hash_otp_code(
    *,
    code: str,
    context: str,
    key_id: str,
    keys: dict[str, str],
) -> str:
    """Compute an HMAC-SHA256 digest for an OTP using the key identified by key_id."""
    secret = keys.get(key_id)
    if not secret:
        raise ValueError(f"Unknown OTP HMAC key_id: {key_id!r}")
    payload = f"{context}:{code}".encode("utf-8")
    return hmac.new(secret.encode("utf-8"), payload, hashlib.sha256).hexdigest()


def verify_otp_code(
    *,
    code: str,
    expected_hash: str,
    context: str,
    key_id: str,
    keys: dict[str, str],
) -> bool:
    """Verify an OTP in constant time against the key_id stored on the OTP row."""
    if not code or not expected_hash or key_id not in keys:
        return False
    candidate = hash_otp_code(code=code, context=context, key_id=key_id, keys=keys)
    return hmac.compare_digest(candidate, expected_hash)


def generate_refresh_token(tenant_id: uuid.UUID) -> str:
    """Generate a tenant-prefixed 384-bit opaque refresh token for RLS-scoped lookup."""
    return f"{tenant_id.hex}.{secrets.token_urlsafe(48)}"


def parse_refresh_token_tenant(raw_token: str) -> uuid.UUID | None:
    """Extract the UUID tenant prefix from a refresh cookie, returning None if malformed."""
    if not raw_token or "." not in raw_token:
        return None
    prefix, _, secret_part = raw_token.partition(".")
    if len(secret_part) < 32:
        return None
    try:
        return uuid.UUID(hex=prefix)
    except ValueError:
        return None


def hash_refresh_token(raw_token: str, secret_key: str) -> str:
    """Compute keyed HMAC-SHA256 digest of a refresh token for DB storage/lookup."""
    return hmac.new(
        secret_key.encode("utf-8"), raw_token.encode("utf-8"), hashlib.sha256
    ).hexdigest()


def create_access_token(
    *,
    user_id: uuid.UUID,
    tenant_id: uuid.UUID,
    role: str,
    secret_key: str,
    ttl_minutes: int,
) -> tuple[str, int]:
    """Create a short-lived HS256-pinned JWT access token and return (token, ttl_seconds)."""
    if not secret_key:
        raise ValueError("JWT signing secret must be configured.")
    now = datetime.now(timezone.utc)
    ttl_seconds = ttl_minutes * 60
    iat = int(now.timestamp())
    exp = int((now + timedelta(seconds=ttl_seconds)).timestamp())
    claims = {
        "sub": str(user_id),
        "tenant_id": str(tenant_id),
        "role": role,
        "jti": str(uuid.uuid4()),
        "iat": iat,
        "exp": exp,
    }
    token = jwt.encode(claims, secret_key, algorithm="HS256")
    return token, ttl_seconds


def decode_access_token(token: str, secret_key: str) -> dict[str, Any]:
    """Decode and validate an access JWT strictly with pinned HS256 algorithm."""
    if not secret_key:
        raise InvalidTokenError("JWT secret unavailable.")
    return jwt.decode(
        token,
        secret_key,
        algorithms=ALLOWED_JWT_ALGORITHMS,
        options={"require": ["sub", "tenant_id", "role", "jti", "iat", "exp"]},
    )
