"""EmailSender protocol and SIMULATED console implementation."""

from __future__ import annotations

import logging
from typing import Protocol


email_logger = logging.getLogger("prepai.email")


class EmailSender(Protocol):
    """Abstract email delivery interface for OTPs and invitations.

    Note: Phase 1 dispatches via FastAPI BackgroundTasks (not durable across restarts);
    email delivery moves to the transactional outbox/worker in Phase 2.
    """

    def send_otp(
        self,
        *,
        to_email: str,
        otp_code: str,
        tenant_slug: str,
        app_env: str,
    ) -> None:
        """Deliver a one-time verification code to the recipient."""

    def send_invite(
        self,
        *,
        to_email: str,
        invite_token: str,
        tenant_slug: str,
        role: str,
        app_env: str,
    ) -> None:
        """Deliver an invitation token to the recipient."""


class ConsoleEmailSender:
    """SIMULATED email sender for zero-cost local development.

    Never logs raw OTP or invite token values outside app_env == 'development'.
    """

    def send_otp(
        self,
        *,
        to_email: str,
        otp_code: str,
        tenant_slug: str,
        app_env: str,
    ) -> None:
        if app_env == "development":
            email_logger.info(
                "[SIMULATED EMAIL] tenant=%s recipient=%s otp=%s",
                tenant_slug,
                to_email,
                otp_code,
            )
        else:
            email_logger.info(
                "[SIMULATED EMAIL] tenant=%s otp_dispatched=true",
                tenant_slug,
            )

    def send_invite(
        self,
        *,
        to_email: str,
        invite_token: str,
        tenant_slug: str,
        role: str,
        app_env: str,
    ) -> None:
        if app_env == "development":
            email_logger.info(
                "[SIMULATED EMAIL] tenant=%s recipient=%s role=%s invite_token=%s",
                tenant_slug,
                to_email,
                role,
                invite_token,
            )
        else:
            email_logger.info(
                "[SIMULATED EMAIL] tenant=%s role=%s invite_dispatched=true",
                tenant_slug,
                role,
            )
