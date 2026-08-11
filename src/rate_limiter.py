"""Sliding-window rate limiter for password-reset requests (FR8).

Two INDEPENDENT sliding-window buckets are maintained, each enforced on its
own — neither bucket's outcome affects the other:

  - Per-account bucket: keyed by hashed email, 3 requests / 15-minute window.
  - Per-IP bucket:       keyed by hashed source IP, 10 requests / 15-minute
                          window.

Both must be checked by the caller; either bucket denying a request means
the request should be treated as rate-limited (see ``auth_api.py``).

Uses an in-memory store suitable for single-process use; swap the backend
for a Redis-backed implementation in production.
No third-party dependencies — standard library only.
"""

import hashlib
import time
from collections import deque
from threading import Lock
from typing import Deque, Dict


# Per-account (email) sliding window — baseline (T02).
_ACCOUNT_WINDOW_SECONDS: int = 15 * 60   # 15 minutes
_ACCOUNT_MAX_REQUESTS: int = 3

# Per-IP sliding window — independent bucket (T03 / Condition 3).
_IP_WINDOW_SECONDS: int = 15 * 60        # 15 minutes
_IP_MAX_REQUESTS: int = 10


class RateLimiter:
    """Thread-safe sliding-window rate limiter with independent
    per-account and per-IP buckets."""

    def __init__(
        self,
        max_requests: int = _ACCOUNT_MAX_REQUESTS,
        window_seconds: int = _ACCOUNT_WINDOW_SECONDS,
        ip_max_requests: int = _IP_MAX_REQUESTS,
        ip_window_seconds: int = _IP_WINDOW_SECONDS,
    ) -> None:
        self._max_requests = max_requests
        self._window_seconds = window_seconds
        self._ip_max_requests = ip_max_requests
        self._ip_window_seconds = ip_window_seconds
        self._account_buckets: Dict[str, Deque[float]] = {}
        self._ip_buckets: Dict[str, Deque[float]] = {}
        self._lock = Lock()

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _hash_key(value: str) -> str:
        """Return a stable, one-way key for *value* — never store raw PII."""
        return hashlib.sha256(value.lower().encode()).hexdigest()

    @staticmethod
    def _purge_old(timestamps: Deque[float], now: float, window_seconds: int) -> None:
        while timestamps and timestamps[0] < now - window_seconds:
            timestamps.popleft()

    def _check_and_record(
        self,
        buckets: Dict[str, Deque[float]],
        key: str,
        max_requests: int,
        window_seconds: int,
        now: float,
    ) -> bool:
        """Return True and record *now* if the bucket for *key* has capacity."""
        bucket = buckets.setdefault(key, deque())
        self._purge_old(bucket, now, window_seconds)
        if len(bucket) >= max_requests:
            return False
        bucket.append(now)
        return True

    # ------------------------------------------------------------------
    # Public API — per-account bucket
    # ------------------------------------------------------------------

    def is_allowed(self, email: str) -> bool:
        """Return True if *email*'s account bucket has not exceeded its limit."""
        key = self._hash_key(email)
        now = time.monotonic()
        with self._lock:
            return self._check_and_record(
                self._account_buckets, key, self._max_requests, self._window_seconds, now
            )

    def reset(self, email: str) -> None:
        """Clear account rate-limit state for *email* (test helper / admin action)."""
        key = self._hash_key(email)
        with self._lock:
            self._account_buckets.pop(key, None)

    # ------------------------------------------------------------------
    # Public API — per-IP bucket (independent of the account bucket)
    # ------------------------------------------------------------------

    def is_ip_allowed(self, ip_address: str) -> bool:
        """Return True if *ip_address*'s bucket has not exceeded its limit.

        Enforced completely independently of :meth:`is_allowed` — an IP can
        be blocked while unrelated accounts remain unaffected, and vice versa.
        """
        key = self._hash_key(ip_address)
        now = time.monotonic()
        with self._lock:
            return self._check_and_record(
                self._ip_buckets, key, self._ip_max_requests, self._ip_window_seconds, now
            )

    def reset_ip(self, ip_address: str) -> None:
        """Clear IP rate-limit state for *ip_address* (test helper / admin action)."""
        key = self._hash_key(ip_address)
        with self._lock:
            self._ip_buckets.pop(key, None)
