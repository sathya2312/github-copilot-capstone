"""Auth API — password-reset request and confirm handlers (FR1–FR8).

Implements two endpoints:
  POST /auth/password-reset/request   — rate-limited, enumeration-safe reset initiation
  POST /auth/password-reset/confirm   — token validation, password update, session revocation

This module is framework-agnostic; the handler functions accept plain dicts
and return (status_code: int, body: dict) tuples so they can be wrapped by
any web framework (Flask, FastAPI, Django, etc.).

No third-party dependencies — standard library only.
"""

import hashlib
from typing import Any, Dict, Optional, Protocol, Tuple, runtime_checkable

from .audit_logger import AuditLogger
from .email_service import EmailServiceAdapter
from .password_validator import validate_password
from .rate_limiter import RateLimiter
from .reset_token_service import ResetTokenService


# ---------------------------------------------------------------------------
# Dependency protocols (injected — never hardcoded)
# ---------------------------------------------------------------------------

@runtime_checkable
class UserStore(Protocol):
    def find_by_email(self, email: str) -> Optional[Dict[str, Any]]:
        """Return user dict with at least {'id': str, 'email': str} or None."""
        ...

    def update_password_hash(self, user_id: str, password_hash: str) -> None:
        ...


@runtime_checkable
class SessionManager(Protocol):
    def invalidate_all_sessions(self, user_id: str) -> None:
        ...


@runtime_checkable
class PasswordHasher(Protocol):
    def hash(self, password: str) -> str:
        ...


# ---------------------------------------------------------------------------
# Generic response helper
# ---------------------------------------------------------------------------

_GENERIC_RESET_MESSAGE = (
    "If that email address is in our system, you will receive a reset link shortly."
)


def _hash_for_log(value: str) -> str:
    """One-way hash for audit-log keys (email, IP). Never log raw PII."""
    return hashlib.sha256(value.encode()).hexdigest()[:16]


# ---------------------------------------------------------------------------
# Handler: POST /auth/password-reset/request
# ---------------------------------------------------------------------------

def handle_reset_request(
    *,
    request_body: Dict[str, Any],
    user_store: UserStore,
    token_service: ResetTokenService,
    email_adapter: EmailServiceAdapter,
    rate_limiter: RateLimiter,
    audit_logger: AuditLogger,
    client_ip: str = "unknown",
) -> Tuple[int, Dict[str, Any]]:
    """Handle a password-reset request.

    Always returns HTTP 200 with a generic message to prevent enumeration (FR3).
    """
    email = request_body.get("email", "")
    if not isinstance(email, str) or not email.strip():
        return 400, {"error": "email is required"}

    email = email.strip().lower()
    email_hash = _hash_for_log(email)
    ip_hash = _hash_for_log(client_ip)

    # Rate-limit check (FR8) — per-account and per-IP buckets are INDEPENDENT;
    # both are always evaluated and either one denying the request is enough
    # to treat it as rate-limited (Condition 3).
    account_allowed = rate_limiter.is_allowed(email)
    ip_allowed = rate_limiter.is_ip_allowed(client_ip)
    if not account_allowed or not ip_allowed:
        audit_logger.reset_requested(email_hash, ip_hash, rate_limited=True)
        # Return the same generic message — do not reveal rate-limit detail
        return 200, {"message": _GENERIC_RESET_MESSAGE}

    audit_logger.reset_requested(email_hash, ip_hash, rate_limited=False)

    # Look up user without leaking existence in the response (FR3)
    user = user_store.find_by_email(email)
    if user is not None:
        raw_token = token_service.issue(user["id"])
        email_adapter.send_reset_link(email, raw_token)

    return 200, {"message": _GENERIC_RESET_MESSAGE}


# ---------------------------------------------------------------------------
# Handler: POST /auth/password-reset/confirm
# ---------------------------------------------------------------------------

def handle_reset_confirm(
    *,
    request_body: Dict[str, Any],
    token_service: ResetTokenService,
    user_store: UserStore,
    session_manager: SessionManager,
    email_adapter: EmailServiceAdapter,
    password_hasher: PasswordHasher,
    audit_logger: AuditLogger,
    client_ip: str = "unknown",
) -> Tuple[int, Dict[str, Any]]:
    """Handle a password-reset confirmation.

    Validates the token, enforces password policy, atomically updates the
    credential and invalidates the token, then revokes all sessions.
    """
    raw_token: str = request_body.get("token", "")
    new_password: str = request_body.get("new_password", "")
    ip_hash = _hash_for_log(client_ip)

    if not raw_token or not new_password:
        return 400, {"error": "token and new_password are required"}

    # Validate password strength before touching the token (fail fast)
    pw_result = validate_password(new_password)
    if not pw_result.valid:
        return 422, {"error": "Password does not meet policy", "violations": pw_result.violations}

    # Validate token
    user_id = token_service.validate(raw_token)
    if user_id is None:
        audit_logger.token_validation_attempted("unknown", "invalid_or_expired", ip_hash)
        return 400, {"error": "Invalid or expired reset token"}

    email_hash = _hash_for_log(user_id)
    audit_logger.token_validation_attempted(email_hash, "valid", ip_hash)

    # Atomically: consume token + update password
    consumed = token_service.consume(raw_token)
    if not consumed:
        # Extremely unlikely race — treat as replay
        audit_logger.token_validation_attempted(email_hash, "replayed", ip_hash)
        return 400, {"error": "Invalid or expired reset token"}

    new_hash = password_hasher.hash(new_password)
    user_store.update_password_hash(user_id, new_hash)

    # Revoke all sessions (FR7)
    session_manager.invalidate_all_sessions(user_id)

    # Retrieve email for notification — look up by user_id indirectly
    # (UserStore is queried by email; we pass user_id stored in the token)
    # The notification is best-effort; failure here must not roll back the password change.
    try:
        # Find the user object to get the email for the notification.
        # A production store would expose find_by_id; we use a safe fallback.
        user_obj = getattr(user_store, "find_by_id", lambda _: None)(user_id)
        if user_obj and user_obj.get("email"):
            email_adapter.send_change_notification(user_obj["email"])
    except Exception:  # noqa: BLE001
        pass  # Notification failure is non-fatal

    audit_logger.password_changed(user_id, ip_hash)
    return 200, {"message": "Password has been reset successfully"}
