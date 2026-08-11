"""
Notification Adapter — dispatches transfer confirmation notifications.

Production implementations call the internal notification service API.
The stub captures calls for unit-test assertion.
"""

from __future__ import annotations


class NotificationAdapter:
    """Interface for sending transfer notifications."""

    def send_transfer_confirmation(
        self,
        *,
        customer_id: str,
        trn: str,
        amount: float,
        currency: str,
    ) -> None:
        raise NotImplementedError


class CapturingNotificationAdapter(NotificationAdapter):
    """
    In-memory stub that records notification calls for test assertion.
    """

    def __init__(self) -> None:
        self.sent: list[dict] = []

    def send_transfer_confirmation(
        self,
        *,
        customer_id: str,
        trn: str,
        amount: float,
        currency: str,
    ) -> None:
        self.sent.append(
            {
                "customer_id": customer_id,
                "trn": trn,
                "amount": amount,
                "currency": currency,
            }
        )
