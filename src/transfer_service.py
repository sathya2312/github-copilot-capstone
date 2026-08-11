"""
Transfer Service — core business logic for own-account fund transfers.

Responsibilities:
- Ownership validation (FR1, Design-Review Finding 3)
- Amount and limit validation (FR3, FR9)
- Step-up authentication signal (NFR1, DR Finding 8)
- Idempotency key enforcement (NFR6)
- AML pass-through (NFR8)
- Core Banking Adapter orchestration with outbox/PENDING-first pattern (DR Finding 2)
- TRN generation (FR5)
- Transfer state machine: PENDING → SCHEDULED | COMPLETED | FAILED
- Scheduler integration for future-dated transfers (FR4, FR8)
"""

from __future__ import annotations

import uuid
from datetime import date, datetime, timezone
from typing import Any

from .audit_logger import AuditLogger
from .aml_hook import AmlHook, AmlDecision
from .config_client import ConfigServiceClient
from .core_banking_adapter import CoreBankingAdapter
from .notification_adapter import NotificationAdapter
from .transfer_repository import TransferRepository, TransferStatus


class StepUpRequiredError(Exception):
    """Raised when the transfer amount exceeds the high-value threshold."""


class TransferService:
    """
    Orchestrates all business logic for initiating, retrieving, and cancelling
    own-account fund transfers.
    """

    def __init__(
        self,
        repository: TransferRepository,
        core_banking: CoreBankingAdapter,
        config_client: ConfigServiceClient,
        aml_hook: AmlHook,
        notification: NotificationAdapter,
        audit_logger: AuditLogger,
    ) -> None:
        self._repo = repository
        self._core_banking = core_banking
        self._config = config_client
        self._aml = aml_hook
        self._notification = notification
        self._audit = audit_logger

    # ------------------------------------------------------------------
    # Account listing
    # ------------------------------------------------------------------

    def get_accounts(self, customer_id: str) -> list[dict]:
        """Return all accounts owned by customer_id with available balances."""
        account_ids = self._core_banking.list_accounts(customer_id)
        result = []
        for account_id in account_ids:
            balance = self._core_banking.get_balance(account_id)
            result.append({"account_id": account_id, "available_balance": balance})
        return result

    # ------------------------------------------------------------------
    # Transfer initiation
    # ------------------------------------------------------------------

    def initiate_transfer(
        self,
        *,
        customer_id: str,
        source_account_id: str,
        destination_account_id: str,
        amount: float,
        currency: str,
        execution_date: date | None,
        idempotency_key: str,
    ) -> dict:
        """
        Initiate an immediate or future-dated own-account fund transfer.

        Raises:
            StepUpRequiredError: amount exceeds high-value threshold.
            PermissionError: source or destination account not owned by customer.
            ValueError: amount exceeds available balance or daily limit.
        """
        # Idempotency: return cached result if key already seen
        existing = self._repo.find_by_idempotency_key(idempotency_key)
        if existing is not None:
            return self._transfer_response(existing)

        # Ownership validation (DR Finding 3)
        owned_accounts = self._core_banking.list_accounts(customer_id)
        if source_account_id not in owned_accounts:
            raise PermissionError(f"Source account {source_account_id[-4:]} does not belong to the authenticated customer.")
        if destination_account_id not in owned_accounts:
            raise PermissionError(f"Destination account {destination_account_id[-4:]} does not belong to the authenticated customer.")

        # Limits check (FR9)
        limits = self._config.get_limits(customer_id)
        if amount > limits["per_transaction_limit"]:
            raise ValueError(
                f"Amount exceeds per-transaction limit of {limits['per_transaction_limit']}."
            )

        # Step-up authentication signal (NFR1, DR Finding 8)
        if amount >= limits["high_value_threshold"]:
            raise StepUpRequiredError(
                f"Transfer amount meets or exceeds the high-value threshold of {limits['high_value_threshold']}."
            )

        # Daily limit accumulation (FR9)
        daily_total = self._repo.daily_total(customer_id, date.today())
        if daily_total + amount > limits["daily_limit"]:
            raise ValueError(
                f"Transfer would exceed daily limit of {limits['daily_limit']}."
            )

        # Balance check (FR2, FR3)
        available_balance = self._core_banking.get_balance(source_account_id)
        if amount > available_balance:
            raise ValueError(
                f"Insufficient balance. Available: {available_balance}, requested: {amount}."
            )

        # Generate TRN (FR5)
        trn = str(uuid.uuid4())
        now = datetime.now(tz=timezone.utc)

        # Determine initial state
        is_future = execution_date is not None and execution_date >= date.today()
        initial_status = TransferStatus.SCHEDULED if is_future else TransferStatus.PENDING

        # Outbox / PENDING-first pattern (DR Finding 2): persist before calling Core Banking
        record = self._repo.create(
            trn=trn,
            customer_id=customer_id,
            source_account_id=source_account_id,
            destination_account_id=destination_account_id,
            amount=amount,
            currency=currency,
            status=initial_status,
            execution_date=execution_date or date.today(),
            idempotency_key=idempotency_key,
            created_at=now,
        )

        self._audit.log(
            event="transfer_initiated",
            trn=trn,
            customer_id=customer_id,
            status=initial_status.value,
        )

        if is_future:
            # Future-dated: no ledger call yet; scheduler will pick it up
            return self._transfer_response(record)

        # AML screening (NFR8)
        aml_decision = self._aml.screen(
            customer_id=customer_id,
            source_account_id=source_account_id,
            destination_account_id=destination_account_id,
            amount=amount,
            currency=currency,
        )
        if aml_decision == AmlDecision.BLOCK:
            self._repo.update_status(trn, TransferStatus.FAILED)
            self._audit.log(event="transfer_aml_blocked", trn=trn, customer_id=customer_id)
            raise ValueError("Transfer blocked by compliance screening.")

        # Execute via Core Banking Adapter
        try:
            self._core_banking.submit_transfer(
                debit_account=source_account_id,
                credit_account=destination_account_id,
                amount=amount,
                currency=currency,
                reference=trn,
            )
        except Exception:
            self._repo.update_status(trn, TransferStatus.FAILED)
            self._audit.log(event="transfer_failed", trn=trn, customer_id=customer_id)
            raise

        self._repo.update_status(trn, TransferStatus.COMPLETED)
        self._audit.log(event="transfer_completed", trn=trn, customer_id=customer_id)
        self._notification.send_transfer_confirmation(
            customer_id=customer_id,
            trn=trn,
            amount=amount,
            currency=currency,
        )

        return self._transfer_response(self._repo.find_by_trn(trn))

    # ------------------------------------------------------------------
    # History / lookup
    # ------------------------------------------------------------------

    def get_transfer_history(self, customer_id: str, *, page: int, page_size: int) -> dict:
        """Return paginated transfer history for the given customer."""
        records, total = self._repo.list_by_customer(customer_id, page=page, page_size=page_size)
        return {
            "transfers": [self._transfer_response(r) for r in records],
            "page": page,
            "page_size": page_size,
            "total": total,
        }

    def get_transfer(self, customer_id: str, trn: str) -> dict | None:
        """Return a single transfer record or None if not found / not owned."""
        record = self._repo.find_by_trn(trn)
        if record is None or record["customer_id"] != customer_id:
            return None
        return self._transfer_response(record)

    # ------------------------------------------------------------------
    # Cancellation (FR8)
    # ------------------------------------------------------------------

    def cancel_transfer(self, customer_id: str, trn: str) -> None:
        """
        Cancel a SCHEDULED transfer.

        Raises:
            LookupError: transfer not found.
            PermissionError: transfer does not belong to customer.
            ValueError: transfer is not in SCHEDULED state.
        """
        record = self._repo.find_by_trn(trn)
        if record is None:
            raise LookupError(f"Transfer {trn} not found.")
        if record["customer_id"] != customer_id:
            raise PermissionError("Transfer does not belong to the authenticated customer.")
        if record["status"] != TransferStatus.SCHEDULED.value:
            raise ValueError(f"Transfer {trn} cannot be cancelled in status '{record['status']}'.")

        self._repo.update_status(trn, TransferStatus.CANCELLED)
        self._audit.log(event="transfer_cancelled", trn=trn, customer_id=customer_id)

    # ------------------------------------------------------------------
    # Execution of due future-dated transfers (called by Scheduler)
    # ------------------------------------------------------------------

    def execute_due_transfers(self) -> list[str]:
        """
        Execute all SCHEDULED transfers whose execution_date is today or earlier.
        Returns a list of TRNs processed.
        """
        due = self._repo.list_due_scheduled(as_of=date.today())
        processed: list[str] = []
        for record in due:
            try:
                self._execute_scheduled(record)
                processed.append(record["trn"])
            except Exception:
                # Per-transfer error resilience: log and continue
                self._audit.log(
                    event="transfer_execution_error",
                    trn=record["trn"],
                    customer_id=record["customer_id"],
                )
        return processed

    def _execute_scheduled(self, record: dict) -> None:
        """Execute a single previously-scheduled transfer."""
        trn = record["trn"]
        # AML re-screen on execution day
        aml_decision = self._aml.screen(
            customer_id=record["customer_id"],
            source_account_id=record["source_account_id"],
            destination_account_id=record["destination_account_id"],
            amount=record["amount"],
            currency=record["currency"],
        )
        if aml_decision == AmlDecision.BLOCK:
            self._repo.update_status(trn, TransferStatus.FAILED)
            self._audit.log(event="transfer_aml_blocked", trn=trn, customer_id=record["customer_id"])
            return

        available = self._core_banking.get_balance(record["source_account_id"])
        if record["amount"] > available:
            self._repo.update_status(trn, TransferStatus.FAILED)
            self._audit.log(event="transfer_failed_insufficient_balance", trn=trn, customer_id=record["customer_id"])
            return

        self._core_banking.submit_transfer(
            debit_account=record["source_account_id"],
            credit_account=record["destination_account_id"],
            amount=record["amount"],
            currency=record["currency"],
            reference=trn,
        )
        self._repo.update_status(trn, TransferStatus.COMPLETED)
        self._audit.log(event="transfer_completed", trn=trn, customer_id=record["customer_id"])
        self._notification.send_transfer_confirmation(
            customer_id=record["customer_id"],
            trn=trn,
            amount=record["amount"],
            currency=record["currency"],
        )

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _transfer_response(record: dict) -> dict:
        return {
            "trn": record["trn"],
            "source_account_id": record["source_account_id"],
            "destination_account_id": record["destination_account_id"],
            "amount": record["amount"],
            "currency": record["currency"],
            "status": record["status"],
            "execution_date": str(record["execution_date"]),
            "created_at": str(record["created_at"]),
        }
