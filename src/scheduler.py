"""
Scheduler — polls SCHEDULED transfers and triggers execution.

Uses APScheduler for in-process scheduling in v1.
Replace with Celery Beat before horizontal scale-out.
"""

from __future__ import annotations

from .transfer_service import TransferService


class Scheduler:
    """
    Executes due future-dated transfers by delegating to TransferService.
    """

    def __init__(self, service: TransferService) -> None:
        self._service = service

    def run_due_transfers(self) -> list[str]:
        """
        Trigger execution of all SCHEDULED transfers due today or earlier.
        Returns a list of processed TRNs.
        """
        return self._service.execute_due_transfers()
