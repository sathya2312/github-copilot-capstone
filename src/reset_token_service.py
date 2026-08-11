"""Reset-token lifecycle management (FR2, FR4, FR5).

- Tokens are CSPRNG-generated (``secrets.token_urlsafe``).
- Only the SHA-256 hash is persisted — the raw token is never stored.
- Each token entry carries: hash, user_id, expiry timestamp, used flag.
- Hash comparisons use ``hmac.compare_digest`` exclusively — never ``==`` —
  to avoid leaking timing information about partial matches.

No third-party dependencies — standard library only.
"""

import hashlib
import hmac
import secrets
import time
from dataclasses import dataclass
from typing import Dict, Optional


TOKEN_TTL_SECONDS: int = 30 * 60   # 30 minutes (Condition 1 — mandatory)
TOKEN_BYTES: int = 32               # 256-bit raw token


@dataclass
class _TokenRecord:
    user_id: str
    expires_at: float
    used: bool = False


class ResetTokenService:
    """Create, validate, and invalidate password-reset tokens."""

    def __init__(self, ttl_seconds: int = TOKEN_TTL_SECONDS) -> None:
        self._ttl = ttl_seconds
        # Map: sha256(raw_token) -> _TokenRecord
        self._store: Dict[str, _TokenRecord] = {}

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _hash(raw_token: str) -> str:
        return hashlib.sha256(raw_token.encode()).hexdigest()

    def _find_record(self, raw_token: str) -> Optional[_TokenRecord]:
        """Locate the stored record matching *raw_token*'s hash.

        Compares hashes with ``hmac.compare_digest`` rather than relying on
        dict-key ``==`` equality, so no comparison in this service ever uses
        a variable-time ``==`` on a secret-derived value.
        """
        hashed = self._hash(raw_token)
        for stored_hash, record in self._store.items():
            if hmac.compare_digest(hashed, stored_hash):
                return record
        return None

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def issue(self, user_id: str) -> str:
        """Generate and store a new reset token; return the raw token string."""
        raw = secrets.token_urlsafe(TOKEN_BYTES)
        hashed = self._hash(raw)
        self._store[hashed] = _TokenRecord(
            user_id=user_id,
            expires_at=time.monotonic() + self._ttl,
        )
        return raw

    def validate(self, raw_token: str) -> Optional[str]:
        """Return ``user_id`` if *raw_token* is valid, unexpired, and unused; else ``None``."""
        record = self._find_record(raw_token)
        if record is None:
            return None
        if record.used:
            return None
        if time.monotonic() > record.expires_at:
            return None
        return record.user_id

    def consume(self, raw_token: str) -> bool:
        """Mark token as used (call atomically with password update). Return True on success."""
        record = self._find_record(raw_token)
        if record is None or record.used:
            return False
        record.used = True
        return True
