"""
Config Service Client — fetches per-customer-tier transfer limits and thresholds.

Production implementations call the Config Service HTTP API.
The in-memory stub is used in tests.
"""

from __future__ import annotations


class ConfigServiceClient:
    """Interface for fetching transfer configuration limits."""

    def get_limits(self, customer_id: str) -> dict:
        """
        Return:
          {
            "per_transaction_limit": float,
            "daily_limit":           float,
            "high_value_threshold":  float,
          }
        """
        raise NotImplementedError


class StaticConfigServiceClient(ConfigServiceClient):
    """
    Static in-memory config client for tests and local development.

    All customers receive the same limits unless a customer-specific
    override is provided via the `overrides` dict.
    """

    _DEFAULT_LIMITS = {
        "per_transaction_limit": 50_000.0,
        "daily_limit": 100_000.0,
        "high_value_threshold": 10_000.0,
    }

    def __init__(self, overrides: dict[str, dict] | None = None) -> None:
        self._overrides: dict[str, dict] = overrides or {}

    def get_limits(self, customer_id: str) -> dict:
        base = dict(self._DEFAULT_LIMITS)
        base.update(self._overrides.get(customer_id, {}))
        return base
