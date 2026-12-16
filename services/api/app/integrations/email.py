"""Email adapter interface. No real provider is configured yet (see OPEN_DECISIONS)."""
import logging
from typing import Protocol

from app.core.config import get_settings

log = logging.getLogger(__name__)


class EmailSender(Protocol):
    def send_password_reset(self, to: str, token: str) -> None: ...


class DevLogEmailSender:
    """Development stand-in. Logs the reset token ONLY when APP_ENV=development."""

    def send_password_reset(self, to: str, token: str) -> None:
        if get_settings().app_env == "development":
            log.info("dev_password_reset_token", extra={"ctx": {"to": to, "reset_token": token}})
        else:
            log.warning("password_reset_not_sent_no_email_provider_configured")


def get_email_sender() -> EmailSender:
    return DevLogEmailSender()
