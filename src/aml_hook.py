"""
AML Hook — pass-through interface to the AML compliance screening service.

Returns an AmlDecision (ALLOW or BLOCK).  Production implementations
replace the stub with a real HTTP call.
"""

from __future__ import annotations

from enum import Enum


class AmlDecision(Enum):
    ALLOW = "ALLOW"
    BLOCK = "BLOCK"


class AmlHook:
    """Interface for AML compliance screening."""

    def screen(
        self,
        *,
        customer_id: str,
        source_account_id: str,
        destination_account_id: str,
        amount: float,
        currency: str,
    ) -> AmlDecision:
        raise NotImplementedError


class AlwaysAllowAmlHook(AmlHook):
    """Stub that always returns ALLOW — for unit tests and local development."""

    def screen(self, **kwargs) -> AmlDecision:  # type: ignore[override]
        return AmlDecision.ALLOW


class AlwaysBlockAmlHook(AmlHook):
    """Stub that always returns BLOCK — for testing AML-blocked paths."""

    def screen(self, **kwargs) -> AmlDecision:  # type: ignore[override]
        return AmlDecision.BLOCK
