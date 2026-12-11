"""Argon2id-only password hashing and verification utilities."""

from __future__ import annotations

from pwdlib import PasswordHash
from pwdlib.exceptions import UnknownHashError
from pwdlib.hashers.argon2 import Argon2Hasher


# Explicitly configure Argon2id ONLY (reject all legacy hashers)
_PASSWORD_HASHER = PasswordHash((Argon2Hasher(),))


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


# Used to equalize timing when tenant or user does not exist during login
DUMMY_ARGON2ID_HASH: str = hash_password("prepai-timing-equalizer-never-accepted")
