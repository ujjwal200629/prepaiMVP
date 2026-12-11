"""Structured JSON logging utilities with secret/header redaction."""

from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from typing import Any


_SENSITIVE_KEY_MARKERS = (
    "authorization",
    "cookie",
    "password",
    "secret",
    "token",
    "otp",
)


def sanitize_log_payload(payload: dict[str, Any]) -> dict[str, Any]:
    """Redact sensitive keys recursively before writing any structured log."""
    sanitized: dict[str, Any] = {}
    for key, value in payload.items():
        lowered = key.lower()
        if any(marker in lowered for marker in _SENSITIVE_KEY_MARKERS):
            sanitized[key] = "[REDACTED]"
        elif isinstance(value, dict):
            sanitized[key] = sanitize_log_payload(value)
        else:
            sanitized[key] = value
    return sanitized


class JsonFormatter(logging.Formatter):
    """Format log records as single-line JSON strings."""

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        return json.dumps(payload, default=str)


def configure_logging(level: str = "INFO") -> None:
    """Configure root, HTTP, and security loggers with structured JSON output."""
    root = logging.getLogger()
    root.setLevel(level.upper())
    if not root.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(JsonFormatter())
        root.addHandler(handler)

    for logger_name in ("prepai.http", "prepai.security"):
        logging.getLogger(logger_name).setLevel(level.upper())
