"""Email service adapter for password-reset flows (FR2, FR7).

Decoupled from any specific provider via the ``EmailProvider`` protocol.
In production, inject a real provider (e.g., SendGrid, SES adapter).
No third-party dependencies — standard library only.
"""

from typing import Protocol, runtime_checkable


@runtime_checkable
class EmailProvider(Protocol):
    """Minimal interface that a concrete email backend must satisfy."""

    def send(self, to_address: str, subject: str, body: str) -> None:  # pragma: no cover
        ...


class EmailServiceAdapter:
    """Composes and dispatches password-reset emails."""

    _RESET_SUBJECT = "Password Reset Request"
    _CONFIRM_SUBJECT = "Your Password Has Been Changed"

    def __init__(self, provider: EmailProvider, base_url: str) -> None:
        """
        Parameters
        ----------
        provider:
            Concrete email backend (injected — never hardcoded here).
        base_url:
            HTTPS base URL for the application (e.g., ``https://app.example.com``).
            Must not end with '/'.
        """
        if not base_url.startswith("https://"):
            raise ValueError("base_url must use HTTPS")
        self._provider = provider
        self._base_url = base_url.rstrip("/")

    def send_reset_link(self, to_address: str, raw_token: str) -> None:
        """Send a reset-request email with the one-time link."""
        reset_url = f"{self._base_url}/auth/password-reset/confirm?token={raw_token}"
        body = (
            f"You requested a password reset.\n\n"
            f"Click the link below to set a new password (valid for 30 minutes):\n"
            f"{reset_url}\n\n"
            f"If you did not request this, you can safely ignore this email."
        )
        self._provider.send(to_address, self._RESET_SUBJECT, body)

    def send_change_notification(self, to_address: str) -> None:
        """Notify the account owner that their password was successfully changed."""
        body = (
            "Your password was successfully changed.\n\n"
            "If you did not make this change, please contact support immediately."
        )
        self._provider.send(to_address, self._CONFIRM_SUBJECT, body)
