"""Authentication services: registration, OTP verification, login, refresh rotation, logout, and audit throttling."""

from __future__ import annotations

import hashlib
import json
import logging
import threading
import time
import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any

from sqlalchemy import Connection, text

from app.core.config import Settings
from app.core.logging import sanitize_log_payload
from app.core.security import (
    DUMMY_ARGON2ID_HASH,
    create_access_token,
    generate_invite_token,
    generate_otp_code,
    generate_refresh_token,
    hash_invite_token,
    hash_otp_code,
    hash_password,
    hash_refresh_token,
    parse_refresh_token_tenant,
    verify_otp_code,
    verify_password,
)
from app.db.session import set_tenant_context


security_logger = logging.getLogger("prepai.security")


class InvalidCredentialsError(Exception):
    """Generic credential error exposing identical code/message across all failure causes."""

    code = "INVALID_CREDENTIALS"

    def __init__(self) -> None:
        super().__init__("Invalid credentials.")


class InvalidOtpError(Exception):
    """Generic OTP verification error exposing identical code/message across all failure causes."""

    code = "INVALID_OTP"

    def __init__(self) -> None:
        super().__init__("Invalid or expired verification code.")


class InvalidRefreshSessionError(Exception):
    """Raised when refresh token is missing, invalid, revoked, or inactive."""

    code = "INVALID_SESSION"

    def __init__(self) -> None:
        super().__init__("Session is invalid or expired.")


class InvalidInviteError(Exception):
    """Generic invitation error for invalid, email-mismatched, consumed, or expired invites."""

    code = "INVALID_INVITE"

    def __init__(self) -> None:
        super().__init__("Invalid or expired invitation.")


@dataclass(frozen=True)
class InviteCreatedOutcome:
    """Result of admin invite creation carrying the raw token once for email dispatch."""

    invite_id: uuid.UUID
    tenant_id: uuid.UUID
    tenant_slug: str
    email: str
    role: str
    expires_at: datetime
    raw_token: str
    department_id: uuid.UUID | None = None
    batch_id: uuid.UUID | None = None


@dataclass(frozen=True)
class InviteAcceptedOutcome:
    """Result of accepting an invitation and issuing an email verification OTP."""

    user_id: uuid.UUID
    tenant_id: uuid.UUID
    tenant_slug: str
    email: str
    role: str
    otp_code: str


@dataclass(frozen=True)
class AuthenticatedIdentity:
    """Verified user identity returned upon credential check."""

    user_id: uuid.UUID
    tenant_id: uuid.UUID
    email: str
    full_name: str
    role: str = "student"


@dataclass(frozen=True)
class RegistrationOutcome:
    """Result of registration containing optional background OTP dispatch payload."""

    should_send_otp: bool
    tenant_slug: str
    email: str
    otp_code: str | None = None


@dataclass(frozen=True)
class LoginOutcome:
    """Issued access JWT and raw refresh token for HTTP cookie."""

    access_token: str
    expires_in: int
    refresh_token: str
    refresh_max_age: int
    user_id: uuid.UUID
    tenant_id: uuid.UUID
    role: str


class AuditWriteThrottle:
    """In-memory sliding-window cap preventing DB audit log flooding on failed logins."""

    def __init__(self, *, max_events: int, window_seconds: int) -> None:
        self._max_events = max_events
        self._window_seconds = window_seconds
        self._buckets: dict[str, list[float]] = {}
        self._lock = threading.Lock()

    def allow_db_audit(self, key: str) -> bool:
        """Return True if an audit row may be written; False when throttled."""
        now = time.monotonic()
        cutoff = now - self._window_seconds
        with self._lock:
            entries = [t for t in self._buckets.get(key, []) if t > cutoff]
            if len(entries) >= self._max_events:
                self._buckets[key] = entries
                return False
            entries.append(now)
            self._buckets[key] = entries
            return True


def _insert_audit_log(
    conn: Connection,
    *,
    tenant_id: uuid.UUID,
    actor_id: uuid.UUID | None,
    actor_role: str,
    action: str,
    reason: str = "",
    target_type: str | None = None,
    target_id: uuid.UUID | None = None,
    metadata: dict[str, object] | None = None,
) -> None:
    conn.execute(
        text(
            """
            INSERT INTO audit_logs (
                id, tenant_id, actor_id, actor_role, action, reason, target_type, target_id, metadata
            )
            VALUES (
                :id, :tid, :actor_id, :actor_role, :action, :reason, :target_type, :target_id, CAST(:metadata AS jsonb)
            )
            """
        ),
        {
            "id": str(uuid.uuid4()),
            "tid": str(tenant_id),
            "actor_id": str(actor_id) if actor_id else None,
            "actor_role": actor_role,
            "action": action,
            "reason": reason,
            "target_type": target_type,
            "target_id": str(target_id) if target_id else None,
            "metadata": json.dumps(sanitize_log_payload(metadata or {})),
        },
    )


def _active_otp_hmac_key_map(settings: Settings) -> dict[str, str]:
    if settings.otp_hmac_keys:
        return settings.otp_hmac_keys
    # Non-production test fallback if test instantiated without explicit env OTP key
    if settings.app_env != "production":
        return {settings.otp_active_kid: "test-only-otp-hmac-key-never-used-in-prod-0001"}
    raise ValueError("OTP_HMAC_KEYS must be configured in production.")


def _active_jwt_secret(settings: Settings) -> str:
    if settings.jwt_secret_key:
        return settings.jwt_secret_key
    if settings.app_env != "production":
        return "test-only-jwt-signing-secret-never-used-in-prod-0001"
    raise ValueError("JWT_SECRET_KEY must be configured in production.")


def verify_tenant_login_credentials(
    conn: Connection,
    *,
    tenant_slug: str,
    email: str,
    password: str,
) -> AuthenticatedIdentity:
    """Validate tenant slug, active user, and Argon2id password with generic error output."""
    normalized_slug = tenant_slug.strip().lower()
    normalized_email = email.strip().lower()

    tenant = conn.execute(
        text("SELECT id, is_platform FROM public.lookup_active_tenant_by_slug(:slug)"),
        {"slug": normalized_slug},
    ).mappings().first()

    if not tenant:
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


def _issue_email_otp_row(
    conn: Connection,
    *,
    settings: Settings,
    tenant_id: uuid.UUID,
    user_id: uuid.UUID,
    otp_code: str | None = None,
) -> str:
    """Invalidate open email verification OTPs for the user and store a newly hashed OTP."""
    conn.execute(
        text(
            "UPDATE email_otps SET consumed_at = now() "
            "WHERE user_id = :uid AND purpose = 'email_verify' AND consumed_at IS NULL"
        ),
        {"uid": str(user_id)},
    )
    code = otp_code or generate_otp_code()
    otp_keys = _active_otp_hmac_key_map(settings)
    active_kid = settings.otp_active_kid
    otp_ctx = f"{tenant_id}:{user_id}:email_verify"
    otp_digest = hash_otp_code(code=code, context=otp_ctx, key_id=active_kid, keys=otp_keys)
    conn.execute(
        text(
            """
            INSERT INTO email_otps (
                id, tenant_id, user_id, purpose, key_id, otp_hash, attempts, max_attempts, expires_at
            )
            VALUES (
                :id, :tid, :uid, 'email_verify', :kid, :digest, 0, :max_attempts, :exp
            )
            """
        ),
        {
            "id": str(uuid.uuid4()),
            "tid": str(tenant_id),
            "uid": str(user_id),
            "kid": active_kid,
            "digest": otp_digest,
            "max_attempts": settings.otp_max_attempts,
            "exp": datetime.now(timezone.utc) + timedelta(minutes=settings.otp_ttl_minutes),
        },
    )
    return code


def register_student(
    conn: Connection,
    *,
    settings: Settings,
    tenant_slug: str,
    email: str,
    full_name: str,
    password: str,
) -> RegistrationOutcome:
    """Self-register a student for an allowlisted tenant domain with equalized work."""
    normalized_slug = tenant_slug.strip().lower()
    normalized_email = email.strip().lower()
    domain = normalized_email.rsplit("@", 1)[-1]

    # Always perform Argon2id hashing + HMAC work upfront to equalize timing across all paths
    pw_hash = hash_password(password)
    otp_keys = _active_otp_hmac_key_map(settings)
    active_kid = settings.otp_active_kid
    otp_code = generate_otp_code()
    dummy_ctx = f"{normalized_slug}:{normalized_email}:email_verify"
    _ = hash_otp_code(code=otp_code, context=dummy_ctx, key_id=active_kid, keys=otp_keys)

    policy = conn.execute(
        text("SELECT id, is_platform, domain_allowed FROM public.check_tenant_signup_domain(:slug, :domain)"),
        {"slug": normalized_slug, "domain": domain},
    ).mappings().first()

    if not policy or policy["is_platform"] or not policy["domain_allowed"]:
        return RegistrationOutcome(should_send_otp=False, tenant_slug=normalized_slug, email=normalized_email)

    tenant_id: uuid.UUID = policy["id"]
    set_tenant_context(conn, tenant_id)

    existing = conn.execute(
        text("SELECT id, is_email_verified FROM users WHERE lower(email) = :email AND deleted_at IS NULL"),
        {"email": normalized_email},
    ).mappings().first()

    if existing and existing["is_email_verified"]:
        return RegistrationOutcome(should_send_otp=False, tenant_slug=normalized_slug, email=normalized_email)

    if existing:
        user_id: uuid.UUID = existing["id"]
        conn.execute(
            text("UPDATE users SET full_name = :name, password_hash = :pw WHERE id = :id"),
            {"name": full_name.strip(), "pw": pw_hash, "id": str(user_id)},
        )
    else:
        user_id = uuid.uuid4()
        conn.execute(
            text(
                """
                INSERT INTO users (id, tenant_id, email, full_name, password_hash, is_email_verified)
                VALUES (:id, :tid, :email, :name, :pw, false)
                """
            ),
            {
                "id": str(user_id),
                "tid": str(tenant_id),
                "email": normalized_email,
                "name": full_name.strip(),
                "pw": pw_hash,
            },
        )
        conn.execute(
            text(
                """
                INSERT INTO memberships (id, tenant_id, user_id, role, is_active)
                VALUES (:id, :tid, :uid, 'student', true)
                """
            ),
            {"id": str(uuid.uuid4()), "tid": str(tenant_id), "uid": str(user_id)},
        )

    _issue_email_otp_row(
        conn,
        settings=settings,
        tenant_id=tenant_id,
        user_id=user_id,
        otp_code=otp_code,
    )
    _insert_audit_log(
        conn,
        tenant_id=tenant_id,
        actor_id=user_id,
        actor_role="student",
        action="registration_otp_issued",
        reason="allowlisted_self_signup",
    )
    return RegistrationOutcome(
        should_send_otp=True,
        tenant_slug=normalized_slug,
        email=normalized_email,
        otp_code=otp_code,
    )


def verify_email_otp(
    conn: Connection,
    *,
    settings: Settings,
    tenant_slug: str,
    email: str,
    otp_code: str,
) -> None:
    """Verify a 6-digit DB-backed OTP enforcing attempt limit, expiry, and single-use."""
    normalized_slug = tenant_slug.strip().lower()
    normalized_email = email.strip().lower()

    tenant = conn.execute(
        text("SELECT id, is_platform FROM public.lookup_active_tenant_by_slug(:slug)"),
        {"slug": normalized_slug},
    ).mappings().first()
    if not tenant or tenant["is_platform"]:
        raise InvalidOtpError()

    tenant_id: uuid.UUID = tenant["id"]
    set_tenant_context(conn, tenant_id)

    user = conn.execute(
        text("SELECT id FROM users WHERE lower(email) = :email AND deleted_at IS NULL"),
        {"email": normalized_email},
    ).mappings().first()
    if not user:
        raise InvalidOtpError()

    user_id: uuid.UUID = user["id"]
    otp_row = conn.execute(
        text(
            """
            SELECT id, key_id, otp_hash, attempts, max_attempts, expires_at
            FROM email_otps
            WHERE user_id = :uid
              AND purpose = 'email_verify'
              AND consumed_at IS NULL
            ORDER BY created_at DESC
            LIMIT 1
            """
        ),
        {"uid": str(user_id)},
    ).mappings().first()

    if not otp_row:
        raise InvalidOtpError()

    now = datetime.now(timezone.utc)
    if otp_row["expires_at"] <= now or otp_row["attempts"] >= otp_row["max_attempts"]:
        raise InvalidOtpError()

    otp_keys = _active_otp_hmac_key_map(settings)
    otp_ctx = f"{tenant_id}:{user_id}:email_verify"
    is_valid = verify_otp_code(
        code=otp_code.strip(),
        expected_hash=otp_row["otp_hash"],
        context=otp_ctx,
        key_id=otp_row["key_id"],
        keys=otp_keys,
    )

    if not is_valid:
        conn.execute(
            text("UPDATE email_otps SET attempts = attempts + 1 WHERE id = :id"),
            {"id": str(otp_row["id"])},
        )
        raise InvalidOtpError()

    conn.execute(
        text("UPDATE email_otps SET consumed_at = :now WHERE id = :id"),
        {"now": now, "id": str(otp_row["id"])},
    )
    conn.execute(
        text("UPDATE users SET is_email_verified = true WHERE id = :uid"),
        {"uid": str(user_id)},
    )
    _insert_audit_log(
        conn,
        tenant_id=tenant_id,
        actor_id=user_id,
        actor_role="student",
        action="email_verified",
        reason="otp_verified",
    )


def _session_ttls_for_role(settings: Settings, role: str) -> tuple[int, timedelta]:
    if role == "super_admin":
        return (
            settings.super_admin_access_ttl_minutes,
            timedelta(hours=settings.super_admin_refresh_ttl_hours),
        )
    return (
        settings.jwt_access_ttl_minutes,
        timedelta(days=settings.refresh_token_ttl_days),
    )


def login_user(
    conn: Connection,
    *,
    settings: Settings,
    audit_throttle: AuditWriteThrottle,
    client_ip: str,
    tenant_slug: str,
    email: str,
    password: str,
) -> LoginOutcome:
    """Authenticate verified active user+membership, issue short-lived JWT and refresh session."""
    normalized_slug = tenant_slug.strip().lower()
    normalized_email = email.strip().lower()

    tenant = conn.execute(
        text("SELECT id, is_platform FROM public.lookup_active_tenant_by_slug(:slug)"),
        {"slug": normalized_slug},
    ).mappings().first()

    if not tenant:
        verify_password(password, DUMMY_ARGON2ID_HASH)
        security_logger.warning(
            json.dumps(
                sanitize_log_payload(
                    {
                        "event": "login_failed_unknown_tenant",
                        "tenant_slug": normalized_slug,
                        "client_ip": client_ip,
                    }
                )
            )
        )
        raise InvalidCredentialsError()

    tenant_id: uuid.UUID = tenant["id"]
    set_tenant_context(conn, tenant_id)

    row = conn.execute(
        text(
            """
            SELECT u.id AS user_id, u.password_hash, u.is_email_verified, m.role, m.is_active
            FROM users u
            JOIN memberships m ON m.user_id = u.id AND m.tenant_id = u.tenant_id
            WHERE lower(u.email) = :email
              AND u.deleted_at IS NULL
              AND m.deleted_at IS NULL
            """
        ),
        {"email": normalized_email},
    ).mappings().first()

    if not row:
        verify_password(password, DUMMY_ARGON2ID_HASH)
        _record_throttled_login_failure(
            conn,
            audit_throttle=audit_throttle,
            tenant_id=tenant_id,
            actor_id=None,
            client_ip=client_ip,
            email=normalized_email,
            reason="unknown_or_deleted_user",
        )
        raise InvalidCredentialsError()

    pw_ok = verify_password(password, row["password_hash"])
    if not pw_ok or not row["is_email_verified"] or not row["is_active"]:
        _record_throttled_login_failure(
            conn,
            audit_throttle=audit_throttle,
            tenant_id=tenant_id,
            actor_id=row["user_id"],
            client_ip=client_ip,
            email=normalized_email,
            reason="invalid_password_or_inactive",
        )
        raise InvalidCredentialsError()

    user_id: uuid.UUID = row["user_id"]
    role: str = row["role"]
    if (
        settings.app_env == "production"
        and not settings.allow_super_admin_login_without_mfa_in_prod
        and role == "super_admin"
    ):
        security_logger.warning(
            json.dumps(
                sanitize_log_payload(
                    {
                        "event": "super_admin_login_blocked_mfa_required",
                        "tenant_id": str(tenant_id),
                        "user_id": str(user_id),
                        "client_ip": client_ip,
                    }
                )
            )
        )
        _record_throttled_login_failure(
            conn,
            audit_throttle=audit_throttle,
            tenant_id=tenant_id,
            actor_id=user_id,
            client_ip=client_ip,
            email=normalized_email,
            reason="mfa_required_in_production",
        )
        raise InvalidCredentialsError()

    jwt_secret = _active_jwt_secret(settings)
    access_ttl_mins, refresh_ttl = _session_ttls_for_role(settings, role)

    access_token, expires_in = create_access_token(
        user_id=user_id,
        tenant_id=tenant_id,
        role=role,
        secret_key=jwt_secret,
        ttl_minutes=access_ttl_mins,
        issuer=settings.jwt_issuer,
        audience=settings.jwt_audience,
    )

    raw_refresh = generate_refresh_token(tenant_id)
    refresh_hash = hash_refresh_token(raw_refresh, jwt_secret)
    session_id = uuid.uuid4()
    family_id = uuid.uuid4()
    now = datetime.now(timezone.utc)

    conn.execute(
        text(
            """
            INSERT INTO refresh_sessions (
                id, tenant_id, user_id, family_id, token_hash, expires_at
            )
            VALUES (:id, :tid, :uid, :fid, :thash, :exp)
            """
        ),
        {
            "id": str(session_id),
            "tid": str(tenant_id),
            "uid": str(user_id),
            "fid": str(family_id),
            "thash": refresh_hash,
            "exp": now + refresh_ttl,
        },
    )
    _insert_audit_log(
        conn,
        tenant_id=tenant_id,
        actor_id=user_id,
        actor_role=role,
        action="login_succeeded",
        reason="credentials_verified",
        metadata={"client_ip": client_ip},
    )
    return LoginOutcome(
        access_token=access_token,
        expires_in=expires_in,
        refresh_token=raw_refresh,
        refresh_max_age=int(refresh_ttl.total_seconds()),
        user_id=user_id,
        tenant_id=tenant_id,
        role=role,
    )


def _record_throttled_login_failure(
    conn: Connection,
    *,
    audit_throttle: AuditWriteThrottle,
    tenant_id: uuid.UUID,
    actor_id: uuid.UUID | None,
    client_ip: str,
    email: str,
    reason: str,
) -> None:
    email_hash = hashlib.sha256(email.encode("utf-8")).hexdigest()[:16]
    throttle_key = f"{tenant_id}:{client_ip}:{email_hash}"
    if audit_throttle.allow_db_audit(throttle_key):
        _insert_audit_log(
            conn,
            tenant_id=tenant_id,
            actor_id=actor_id,
            actor_role="anonymous",
            action="login_failed",
            reason=reason,
            metadata={"client_ip": client_ip, "email_sha256_prefix": email_hash},
        )
    else:
        security_logger.warning(
            json.dumps(
                sanitize_log_payload(
                    {
                        "event": "login_failed_audit_throttled",
                        "tenant_id": str(tenant_id),
                        "client_ip": client_ip,
                    }
                )
            )
        )


def rotate_refresh_session(
    conn: Connection,
    *,
    settings: Settings,
    raw_refresh_token: str,
) -> LoginOutcome:
    """Rotate refresh token with ~10s concurrent-tab grace window and family reuse revocation."""
    tenant_id = parse_refresh_token_tenant(raw_refresh_token)
    if not tenant_id:
        raise InvalidRefreshSessionError()

    jwt_secret = _active_jwt_secret(settings)
    token_hash = hash_refresh_token(raw_refresh_token, jwt_secret)
    set_tenant_context(conn, tenant_id)
    session = conn.execute(
        text(
            """
            SELECT id, user_id, family_id, replaced_by_session_id, expires_at, revoked_at, revoked_reason
            FROM refresh_sessions
            WHERE token_hash = :thash
            FOR UPDATE
            """
        ),
        {"thash": token_hash},
    ).mappings().first()
    if not session:
        raise InvalidRefreshSessionError()

    now = datetime.now(timezone.utc)
    if session["expires_at"] <= now:
        raise InvalidRefreshSessionError()

    # Check active user & membership on every refresh
    member = conn.execute(
        text(
            """
            SELECT u.id, m.role, m.is_active, u.is_email_verified
            FROM users u
            JOIN memberships m ON m.user_id = u.id AND m.tenant_id = u.tenant_id
            WHERE u.id = :uid
              AND u.deleted_at IS NULL
              AND m.deleted_at IS NULL
            """
        ),
        {"uid": str(session["user_id"])},
    ).mappings().first()
    if not member or not member["is_active"] or not member["is_email_verified"]:
        conn.execute(
            text(
                "UPDATE refresh_sessions SET revoked_at = :now, revoked_reason = 'inactive_member' "
                "WHERE family_id = :fid AND revoked_at IS NULL"
            ),
            {"now": now, "fid": str(session["family_id"])},
        )
        raise InvalidRefreshSessionError()

    role: str = member["role"]
    access_ttl_mins, refresh_ttl = _session_ttls_for_role(settings, role)
    grace_delta = timedelta(seconds=settings.refresh_grace_window_seconds)

    if session["revoked_at"] is not None:
        # Allow a single concurrent-tab grace hit within ~10s ONLY if rotated and child is still active
        in_grace = (
            session["revoked_reason"] == "rotated"
            and session["replaced_by_session_id"] is not None
            and (now - session["revoked_at"]) <= grace_delta
        )
        child_active = False
        if in_grace:
            child_active = (
                conn.execute(
                    text(
                        "SELECT 1 FROM refresh_sessions "
                        "WHERE id = :cid AND revoked_at IS NULL AND expires_at > :now"
                    ),
                    {"cid": str(session["replaced_by_session_id"]), "now": now},
                ).first()
                is not None
            )

        if in_grace and child_active:
            conn.execute(
                text(
                    "UPDATE refresh_sessions SET revoked_reason = 'rotated_grace_used' WHERE id = :id"
                ),
                {"id": str(session["id"])},
            )
            new_raw = generate_refresh_token(tenant_id)
            new_hash = hash_refresh_token(new_raw, jwt_secret)
            new_id = uuid.uuid4()
            conn.execute(
                text(
                    """
                    INSERT INTO refresh_sessions (
                        id, tenant_id, user_id, family_id, parent_session_id, token_hash, expires_at
                    )
                    VALUES (:id, :tid, :uid, :fid, :pid, :thash, :exp)
                    """
                ),
                {
                    "id": str(new_id),
                    "tid": str(tenant_id),
                    "uid": str(session["user_id"]),
                    "fid": str(session["family_id"]),
                    "pid": str(session["id"]),
                    "thash": new_hash,
                    "exp": now + refresh_ttl,
                },
            )
            access_token, expires_in = create_access_token(
                user_id=session["user_id"],
                tenant_id=tenant_id,
                role=role,
                secret_key=jwt_secret,
                ttl_minutes=access_ttl_mins,
                issuer=settings.jwt_issuer,
                audience=settings.jwt_audience,
            )
            return LoginOutcome(
                access_token=access_token,
                expires_in=expires_in,
                refresh_token=new_raw,
                refresh_max_age=int(refresh_ttl.total_seconds()),
                user_id=session["user_id"],
                tenant_id=tenant_id,
                role=role,
            )

        # Real reuse outside grace window or after logout -> revoke entire family & audit!
        conn.execute(
            text(
                "UPDATE refresh_sessions SET revoked_at = :now, revoked_reason = 'reuse_detected' "
                "WHERE family_id = :fid AND revoked_at IS NULL"
            ),
            {"now": now, "fid": str(session["family_id"])},
        )
        _insert_audit_log(
            conn,
            tenant_id=tenant_id,
            actor_id=session["user_id"],
            actor_role=role,
            action="refresh_token_reuse_detected",
            reason="revoked_session_replay",
            target_type="refresh_session_family",
            target_id=session["family_id"],
        )
        raise InvalidRefreshSessionError()

    # Normal rotation S1 -> S2
    new_raw = generate_refresh_token(tenant_id)
    new_hash = hash_refresh_token(new_raw, jwt_secret)
    new_id = uuid.uuid4()
    conn.execute(
        text(
            """
            INSERT INTO refresh_sessions (
                id, tenant_id, user_id, family_id, parent_session_id, token_hash, expires_at
            )
            VALUES (:id, :tid, :uid, :fid, :pid, :thash, :exp)
            """
        ),
        {
            "id": str(new_id),
            "tid": str(tenant_id),
            "uid": str(session["user_id"]),
            "fid": str(session["family_id"]),
            "pid": str(session["id"]),
            "thash": new_hash,
            "exp": now + refresh_ttl,
        },
    )
    conn.execute(
        text(
            """
            UPDATE refresh_sessions
            SET revoked_at = :now,
                revoked_reason = 'rotated',
                replaced_by_session_id = :new_id
            WHERE id = :id
            """
        ),
        {"now": now, "new_id": str(new_id), "id": str(session["id"])},
    )
    access_token, expires_in = create_access_token(
        user_id=session["user_id"],
        tenant_id=tenant_id,
        role=role,
        secret_key=jwt_secret,
        ttl_minutes=access_ttl_mins,
        issuer=settings.jwt_issuer,
        audience=settings.jwt_audience,
    )
    return LoginOutcome(
        access_token=access_token,
        expires_in=expires_in,
        refresh_token=new_raw,
        refresh_max_age=int(refresh_ttl.total_seconds()),
        user_id=session["user_id"],
        tenant_id=tenant_id,
        role=role,
    )


def logout_refresh_session(
    conn: Connection,
    *,
    settings: Settings,
    raw_refresh_token: str | None,
) -> None:
    """Revoke the presented refresh session and record logout audit event."""
    if not raw_refresh_token:
        return
    tenant_id = parse_refresh_token_tenant(raw_refresh_token)
    if not tenant_id:
        return
    jwt_secret = _active_jwt_secret(settings)
    token_hash = hash_refresh_token(raw_refresh_token, jwt_secret)

    set_tenant_context(conn, tenant_id)
    now = datetime.now(timezone.utc)
    revoked = conn.execute(
        text(
            """
            UPDATE refresh_sessions
            SET revoked_at = :now, revoked_reason = 'logout'
            WHERE token_hash = :thash AND revoked_at IS NULL
            RETURNING user_id
            """
        ),
        {"now": now, "thash": token_hash},
    ).first()
    if revoked:
        _insert_audit_log(
            conn,
            tenant_id=tenant_id,
            actor_id=revoked[0],
            actor_role="user",
            action="logout",
            reason="user_logout",
        )


_INVITABLE_ROLES = frozenset({"student", "university_staff", "university_admin"})


def create_invite(
    conn: Connection,
    *,
    settings: Settings,
    tenant_id: uuid.UUID,
    invited_by_user_id: uuid.UUID,
    actor_role: str,
    email: str,
    role: str,
    department_id: uuid.UUID | None = None,
    batch_id: uuid.UUID | None = None,
) -> InviteCreatedOutcome:
    """Create a >=128-bit hashed, single-use, email-bound invitation (optionally binding student cohort)."""
    normalized_email = email.strip().lower()
    if role not in _INVITABLE_ROLES:
        raise ValueError(f"Role {role!r} cannot be invited.")
    if (department_id is not None or batch_id is not None) and role != "student":
        raise ValueError("Department and batch cohorts may only be attached to student invitations.")

    set_tenant_context(conn, tenant_id)
    is_uni = conn.execute(
        text("SELECT public.is_university_tenant(:tid)"),
        {"tid": str(tenant_id)},
    ).scalar_one()
    if not is_uni:
        raise PermissionError("Invitations are only permitted within university tenants.")

    if department_id is not None:
        dept_ok = conn.execute(
            text("SELECT 1 FROM tenant_departments WHERE id = :did AND is_active IS TRUE"),
            {"did": str(department_id)},
        ).first()
        if not dept_ok:
            raise LookupError("Department not found in tenant.")

    if batch_id is not None:
        batch_ok = conn.execute(
            text("SELECT 1 FROM tenant_batches WHERE id = :bid AND is_active IS TRUE"),
            {"bid": str(batch_id)},
        ).first()
        if not batch_ok:
            raise LookupError("Batch not found in tenant.")

    now = datetime.now(timezone.utc)
    expires_at = now + timedelta(hours=settings.invite_ttl_hours)

    # Expire prior unused invites for the same email in this tenant
    conn.execute(
        text(
            "UPDATE invites SET expires_at = :now "
            "WHERE lower(email) = :email AND accepted_at IS NULL AND expires_at > :now"
        ),
        {"now": now, "email": normalized_email},
    )

    raw_token = generate_invite_token()
    token_hash = hash_invite_token(raw_token, _active_jwt_secret(settings))
    invite_id = uuid.uuid4()
    conn.execute(
        text(
            """
            INSERT INTO invites (
                id, tenant_id, email, role, department_id, batch_id, token_hash, invited_by, expires_at
            )
            VALUES (:id, :tid, :email, :role, :did, :bid, :thash, :by, :exp)
            """
        ),
        {
            "id": str(invite_id),
            "tid": str(tenant_id),
            "email": normalized_email,
            "role": role,
            "did": str(department_id) if department_id else None,
            "bid": str(batch_id) if batch_id else None,
            "thash": token_hash,
            "by": str(invited_by_user_id),
            "exp": expires_at,
        },
    )

    email_hash_prefix = hashlib.sha256(normalized_email.encode("utf-8")).hexdigest()[:16]
    _insert_audit_log(
        conn,
        tenant_id=tenant_id,
        actor_id=invited_by_user_id,
        actor_role=actor_role,
        action="invite_created",
        reason="admin_invitation",
        target_type="invite",
        target_id=invite_id,
        metadata={
            "invited_role": role,
            "email_sha256_prefix": email_hash_prefix,
            "department_id": str(department_id) if department_id else None,
            "batch_id": str(batch_id) if batch_id else None,
        },
    )
    return InviteCreatedOutcome(
        invite_id=invite_id,
        tenant_id=tenant_id,
        tenant_slug=str(tenant_id),
        email=normalized_email,
        role=role,
        expires_at=expires_at,
        raw_token=raw_token,
        department_id=department_id,
        batch_id=batch_id,
    )


def list_invites(conn: Connection, *, tenant_id: uuid.UUID) -> dict[str, Any]:
    """Return aggregate invite status counts plus strictly PENDING invitations (never accepted/user lists)."""
    set_tenant_context(conn, tenant_id)
    now = datetime.now(timezone.utc)
    count_row = conn.execute(
        text(
            """
            SELECT
                count(*) FILTER (
                    WHERE accepted_at IS NULL AND revoked_at IS NULL AND expires_at > :now
                ) AS pending_count,
                count(*) FILTER (WHERE accepted_at IS NOT NULL) AS accepted_count,
                count(*) FILTER (WHERE revoked_at IS NOT NULL) AS revoked_count,
                count(*) FILTER (
                    WHERE accepted_at IS NULL AND revoked_at IS NULL AND expires_at <= :now
                ) AS expired_count
            FROM invites
            """
        ),
        {"now": now},
    ).mappings().one()

    rows = conn.execute(
        text(
            """
            SELECT id, email, role, department_id, batch_id, expires_at, created_at
            FROM invites
            WHERE accepted_at IS NULL
              AND revoked_at IS NULL
              AND expires_at > :now
            ORDER BY created_at DESC
            """
        ),
        {"now": now},
    ).mappings().all()

    return {
        "counts": {
            "pending": int(count_row["pending_count"]),
            "accepted": int(count_row["accepted_count"]),
            "revoked": int(count_row["revoked_count"]),
            "expired": int(count_row["expired_count"]),
        },
        "invites": [
            {
                "id": str(r["id"]),
                "email": r["email"],
                "role": r["role"],
                "department_id": str(r["department_id"]) if r["department_id"] else None,
                "batch_id": str(r["batch_id"]) if r["batch_id"] else None,
                "expires_at": r["expires_at"].isoformat(),
                "created_at": r["created_at"].isoformat(),
            }
            for r in rows
        ],
    }


def revoke_invite(
    conn: Connection,
    *,
    tenant_id: uuid.UUID,
    actor_id: uuid.UUID,
    actor_role: str,
    invite_id: uuid.UUID,
) -> dict[str, Any]:
    """Revoke a still-pending invitation inside the caller's tenant and audit the action."""
    set_tenant_context(conn, tenant_id)
    now = datetime.now(timezone.utc)
    row = conn.execute(
        text(
            """
            UPDATE invites
            SET revoked_at = :now,
                expires_at = :now
            WHERE id = :iid
              AND accepted_at IS NULL
              AND revoked_at IS NULL
              AND expires_at > :now
            RETURNING id, email, role
            """
        ),
        {"now": now, "iid": str(invite_id)},
    ).mappings().first()
    if not row:
        raise LookupError("Pending invitation not found in tenant.")

    email_hash_prefix = hashlib.sha256(row["email"].strip().lower().encode("utf-8")).hexdigest()[:16]
    _insert_audit_log(
        conn,
        tenant_id=tenant_id,
        actor_id=actor_id,
        actor_role=actor_role,
        action="invite_revoked",
        reason="admin_revoked_pending_invite",
        target_type="invite",
        target_id=row["id"],
        metadata={"role": row["role"], "email_sha256_prefix": email_hash_prefix},
    )
    return {"revoked": True, "invite_id": str(row["id"])}


def accept_invite(
    conn: Connection,
    *,
    settings: Settings,
    tenant_slug: str,
    email: str,
    invite_token: str,
    full_name: str,
    password: str,
) -> InviteAcceptedOutcome:
    """Validate email-bound single-use invite, create unverified user+membership, and issue OTP."""
    normalized_slug = tenant_slug.strip().lower()
    normalized_email = email.strip().lower()

    tenant = conn.execute(
        text("SELECT id, is_platform FROM public.lookup_active_tenant_by_slug(:slug)"),
        {"slug": normalized_slug},
    ).mappings().first()
    if not tenant or tenant["is_platform"]:
        raise InvalidInviteError()

    tenant_id: uuid.UUID = tenant["id"]
    set_tenant_context(conn, tenant_id)
    token_hash = hash_invite_token(invite_token.strip(), _active_jwt_secret(settings))

    invite = conn.execute(
        text(
            """
            SELECT id, email, role, department_id, batch_id, expires_at, accepted_at, revoked_at
            FROM invites
            WHERE token_hash = :thash
            FOR UPDATE
            """
        ),
        {"thash": token_hash},
    ).mappings().first()

    now = datetime.now(timezone.utc)
    if (
        not invite
        or invite["accepted_at"] is not None
        or invite["revoked_at"] is not None
        or invite["expires_at"] <= now
        or invite["email"].strip().lower() != normalized_email
        or invite["role"] not in _INVITABLE_ROLES
    ):
        raise InvalidInviteError()

    role: str = invite["role"]
    pw_hash = hash_password(password)
    existing = conn.execute(
        text("SELECT id, is_email_verified FROM users WHERE lower(email) = :email AND deleted_at IS NULL"),
        {"email": normalized_email},
    ).mappings().first()

    if existing and existing["is_email_verified"]:
        raise InvalidInviteError()

    if existing:
        user_id: uuid.UUID = existing["id"]
        conn.execute(
            text("UPDATE users SET full_name = :name, password_hash = :pw WHERE id = :id"),
            {"name": full_name.strip(), "pw": pw_hash, "id": str(user_id)},
        )
        conn.execute(
            text("UPDATE memberships SET role = :role, is_active = true WHERE user_id = :uid AND deleted_at IS NULL"),
            {"role": role, "uid": str(user_id)},
        )
    else:
        user_id = uuid.uuid4()
        conn.execute(
            text(
                """
                INSERT INTO users (id, tenant_id, email, full_name, password_hash, is_email_verified)
                VALUES (:id, :tid, :email, :name, :pw, false)
                """
            ),
            {
                "id": str(user_id),
                "tid": str(tenant_id),
                "email": normalized_email,
                "name": full_name.strip(),
                "pw": pw_hash,
            },
        )
        conn.execute(
            text(
                """
                INSERT INTO memberships (id, tenant_id, user_id, role, is_active)
                VALUES (:id, :tid, :uid, :role, true)
                """
            ),
            {"id": str(uuid.uuid4()), "tid": str(tenant_id), "uid": str(user_id), "role": role},
        )

    conn.execute(
        text("UPDATE invites SET accepted_at = :now WHERE id = :iid"),
        {"now": now, "iid": str(invite["id"])},
    )

    invite_dept_id: uuid.UUID | None = invite["department_id"]
    invite_batch_id: uuid.UUID | None = invite["batch_id"]
    if role == "student" and (invite_dept_id is not None or invite_batch_id is not None):
        if invite_dept_id is not None:
            dept_ok = conn.execute(
                text("SELECT 1 FROM tenant_departments WHERE id = :did AND is_active IS TRUE"),
                {"did": str(invite_dept_id)},
            ).first()
            if not dept_ok:
                raise InvalidInviteError()
        if invite_batch_id is not None:
            batch_ok = conn.execute(
                text("SELECT 1 FROM tenant_batches WHERE id = :bid AND is_active IS TRUE"),
                {"bid": str(invite_batch_id)},
            ).first()
            if not batch_ok:
                raise InvalidInviteError()
        conn.execute(
            text(
                """
                INSERT INTO student_profiles (
                    id, tenant_id, user_id, target_track, daily_minutes_budget, department_id, batch_id
                )
                VALUES (:id, :tid, :uid, 'data_analyst', 25, :did, :bid)
                ON CONFLICT (tenant_id, user_id) WHERE deleted_at IS NULL DO UPDATE SET
                    department_id = COALESCE(EXCLUDED.department_id, student_profiles.department_id),
                    batch_id = COALESCE(EXCLUDED.batch_id, student_profiles.batch_id),
                    updated_at = now()
                """
            ),
            {
                "id": str(uuid.uuid4()),
                "tid": str(tenant_id),
                "uid": str(user_id),
                "did": str(invite_dept_id) if invite_dept_id else None,
                "bid": str(invite_batch_id) if invite_batch_id else None,
            },
        )

    otp_code = _issue_email_otp_row(
        conn,
        settings=settings,
        tenant_id=tenant_id,
        user_id=user_id,
    )
    _insert_audit_log(
        conn,
        tenant_id=tenant_id,
        actor_id=user_id,
        actor_role=role,
        action="invite_accepted",
        reason="invite_redeemed_pending_otp",
        target_type="invite",
        target_id=invite["id"],
    )
    return InviteAcceptedOutcome(
        user_id=user_id,
        tenant_id=tenant_id,
        tenant_slug=normalized_slug,
        email=normalized_email,
        role=role,
        otp_code=otp_code,
    )
