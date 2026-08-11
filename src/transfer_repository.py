"""
Transfer Repository — Postgres persistence layer for transfer records.

Uses a simple dict-based in-memory store when no DB session is injected
(suitable for unit tests).  Production usage injects a real DB session.

Outbox / PENDING-first pattern:
  call create(...) BEFORE the Core Banking Adapter call, then
  call update_status(...) with COMPLETED or FAILED based on outcome.
"""

from __future__ import annotations

from datetime import date, datetime, timezone
from enum import Enum
from typing import Any


class TransferStatus(Enum):
    PENDING = "PENDING"
    SCHEDULED = "SCHEDULED"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"


class TransferRepository:
    """
    Manages persistence of transfer records.

    The in-memory implementation is intentionally simple and deterministic
    for testing.  A production subclass would override _store with Postgres
    session calls.
    """

    def __init__(self) -> None:
        # Keyed by TRN
        self._by_trn: dict[str, dict] = {}
        # Keyed by idempotency_key
        self._by_idempotency: dict[str, str] = {}  # ikey -> trn

    # ------------------------------------------------------------------
    # Write operations
    # ------------------------------------------------------------------

    def create(
        self,
        *,
        trn: str,
        customer_id: str,
        source_account_id: str,
        destination_account_id: str,
        amount: float,
        currency: str,
        status: TransferStatus,
        execution_date: date,
        idempotency_key: str,
        created_at: datetime,
    ) -> dict:
        record = {
            "trn": trn,
            "customer_id": customer_id,
            "source_account_id": source_account_id,
            "destination_account_id": destination_account_id,
            "amount": amount,
            "currency": currency,
            "status": status.value,
            "execution_date": execution_date,
            "idempotency_key": idempotency_key,
            "created_at": created_at,
        }
        self._by_trn[trn] = record
        self._by_idempotency[idempotency_key] = trn
        return record

    def update_status(self, trn: str, status: TransferStatus) -> None:
        if trn not in self._by_trn:
            raise LookupError(f"Transfer {trn} not found.")
        self._by_trn[trn]["status"] = status.value

    # ------------------------------------------------------------------
    # Read operations
    # ------------------------------------------------------------------

    def find_by_trn(self, trn: str) -> dict | None:
        return self._by_trn.get(trn)

    def find_by_idempotency_key(self, key: str) -> dict | None:
        trn = self._by_idempotency.get(key)
        if trn is None:
            return None
        return self._by_trn.get(trn)

    def list_by_customer(
        self, customer_id: str, *, page: int, page_size: int
    ) -> tuple[list[dict], int]:
        all_records = [r for r in self._by_trn.values() if r["customer_id"] == customer_id]
        all_records.sort(key=lambda r: r["created_at"], reverse=True)
        total = len(all_records)
        start = (page - 1) * page_size
        end = start + page_size
        return all_records[start:end], total

    def list_due_scheduled(self, *, as_of: date) -> list[dict]:
        return [
            r
            for r in self._by_trn.values()
            if r["status"] == TransferStatus.SCHEDULED.value
            and r["execution_date"] <= as_of
        ]

    def daily_total(self, customer_id: str, as_of: date) -> float:
        """Sum of amounts for PENDING/COMPLETED transfers on the given date."""
        total = 0.0
        for r in self._by_trn.values():
            if (
                r["customer_id"] == customer_id
                and r["execution_date"] == as_of
                and r["status"] in {TransferStatus.PENDING.value, TransferStatus.COMPLETED.value}
            ):
                total += r["amount"]
        return total
