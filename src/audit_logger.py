"""Structured, sanitised audit logger for password-reset security events (NFR5).

Rules enforced here:
- Raw tokens are never logged.
- Plaintext passwords are never logged.
- Each record is a JSON line written to the configured sink.

No third-party dependencies — standard library only.
"""

import json
import time
from io import StringIO
from typing import IO, Any, Dict, Optional


_REDACTED = "<REDACTED>"
_SENSITIVE_KEYS = frozenset({"token", "raw_token", "password", "new_password", "secret"})


def _sanitise(data: Dict[str, Any]) -> Dict[str, Any]:
    """Return a shallow copy of *data* with sensitive keys redacted."""
    return {
        k: (_REDACTED if k.lower() in _SENSITIVE_KEYS else v)
        for k, v in data.items()
    }


class AuditLogger:
    """Append-only structured audit logger.

    Parameters
    ----------
    sink:
        A writable file-like object. Use ``open(path, 'a')`` for file-backed
        logs, or ``StringIO()`` in tests.
    """

    def __init__(self, sink: IO[str]) -> None:
        self._sink = sink

    def _write(self, event_type: str, details: Dict[str, Any]) -> None:
        record = {
            "timestamp": time.time(),
            "event": event_type,
            **_sanitise(details),
        }
        self._sink.write(json.dumps(record) + "\n")
        self._sink.flush()

    # ------------------------------------------------------------------
    # Named event helpers
    # ------------------------------------------------------------------

    def reset_requested(self, email_hash: str, ip_hash: str, rate_limited: bool) -> None:
        """Log a password-reset request attempt."""
        self._write(
            "password_reset_requested",
            {"email_hash": email_hash, "ip_hash": ip_hash, "rate_limited": rate_limited},
        )

    def token_validation_attempted(
        self, email_hash: str, outcome: str, ip_hash: Optional[str] = None
    ) -> None:
        """Log a token-validation attempt. ``outcome`` is 'valid', 'invalid', 'expired', or 'replayed'."""
        self._write(
            "token_validation_attempted",
            {"email_hash": email_hash, "outcome": outcome, "ip_hash": ip_hash},
        )

    def password_changed(self, user_id: str, ip_hash: Optional[str] = None) -> None:
        """Log a successful password change."""
        self._write(
            "password_changed",
            {"user_id": user_id, "ip_hash": ip_hash},
        )

    def log(self, event: str, **details: Any) -> None:
        """Generic structured log method. Use for custom event types."""
        self._write(event, details)

