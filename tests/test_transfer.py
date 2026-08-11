"""
Unit tests for Fund Transfer Between Own Accounts.

Covers:
  - Immediate transfer happy path
  - Future-dated transfer scheduling
  - Cancellation of a SCHEDULED transfer
  - Transfer history pagination
  - Duplicate idempotency key (idempotency enforcement)
  - Insufficient balance
  - Per-transaction limit breach
  - Daily limit breach
  - Step-up authentication required
  - AML block
  - Ownership violation on source account
  - Ownership violation on destination account
"""

from __future__ import annotations

import pytest
from datetime import date, datetime, timedelta, timezone
from io import StringIO

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from src.aml_hook import AlwaysAllowAmlHook, AlwaysBlockAmlHook
from src.audit_logger import AuditLogger
from src.config_client import StaticConfigServiceClient
from src.core_banking_adapter import InMemoryCoreBankingAdapter
from src.notification_adapter import CapturingNotificationAdapter
from src.transfer_repository import TransferRepository, TransferStatus
from src.transfer_service import TransferService, StepUpRequiredError
from src.transfer_api import (
    handle_get_accounts,
    handle_post_transfer,
    handle_get_transfers,
    handle_get_transfer,
    handle_delete_transfer,
)


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

CUSTOMER = "cust-001"
ACC_CHEQUE = "acc-cheque-001"
ACC_SAVINGS = "acc-savings-001"
ACC_OTHER = "acc-other-999"  # belongs to a different customer


def _make_service(
    balances: dict | None = None,
    aml=None,
    config_overrides: dict | None = None,
) -> TransferService:
    default_balances = {ACC_CHEQUE: 5_000.0, ACC_SAVINGS: 1_000.0}
    balances = balances or default_balances

    core_banking = InMemoryCoreBankingAdapter(
        accounts={CUSTOMER: [ACC_CHEQUE, ACC_SAVINGS]},
        balances=balances,
    )
    config = StaticConfigServiceClient(overrides=config_overrides)
    aml = aml or AlwaysAllowAmlHook()
    notification = CapturingNotificationAdapter()
    audit = AuditLogger(sink=StringIO())
    repo = TransferRepository()

    return TransferService(
        repository=repo,
        core_banking=core_banking,
        config_client=config,
        aml_hook=aml,
        notification=notification,
        audit_logger=audit,
    )


def _request(body: dict, customer_id: str = CUSTOMER) -> dict:
    return {"customer_id": customer_id, "body": body}


def _immediate_body(amount: float = 100.0, ikey: str = "ikey-001") -> dict:
    return {
        "source_account_id": ACC_CHEQUE,
        "destination_account_id": ACC_SAVINGS,
        "amount": amount,
        "currency": "GBP",
        "idempotency_key": ikey,
    }


# ---------------------------------------------------------------------------
# Test cases
# ---------------------------------------------------------------------------


class TestImmediateTransfer:
    def test_happy_path_returns_201_and_trn(self):
        service = _make_service()
        response = handle_post_transfer(_request(_immediate_body()), service)

        assert response["status"] == 201
        body = response["body"]
        assert "trn" in body
        assert body["status"] == TransferStatus.COMPLETED.value
        assert body["amount"] == 100.0

    def test_balance_is_debited_after_transfer(self):
        core_banking = InMemoryCoreBankingAdapter(
            accounts={CUSTOMER: [ACC_CHEQUE, ACC_SAVINGS]},
            balances={ACC_CHEQUE: 5_000.0, ACC_SAVINGS: 1_000.0},
        )
        service = TransferService(
            repository=TransferRepository(),
            core_banking=core_banking,
            config_client=StaticConfigServiceClient(),
            aml_hook=AlwaysAllowAmlHook(),
            notification=CapturingNotificationAdapter(),
            audit_logger=AuditLogger(sink=StringIO()),
        )
        handle_post_transfer(_request(_immediate_body(500.0)), service)
        assert core_banking.get_balance(ACC_CHEQUE) == pytest.approx(4_500.0)
        assert core_banking.get_balance(ACC_SAVINGS) == pytest.approx(1_500.0)

    def test_notification_sent_on_completion(self):
        notification = CapturingNotificationAdapter()
        service = TransferService(
            repository=TransferRepository(),
            core_banking=InMemoryCoreBankingAdapter(
                accounts={CUSTOMER: [ACC_CHEQUE, ACC_SAVINGS]},
                balances={ACC_CHEQUE: 5_000.0, ACC_SAVINGS: 1_000.0},
            ),
            config_client=StaticConfigServiceClient(),
            aml_hook=AlwaysAllowAmlHook(),
            notification=notification,
            audit_logger=AuditLogger(sink=StringIO()),
        )
        handle_post_transfer(_request(_immediate_body()), service)
        assert len(notification.sent) == 1
        assert notification.sent[0]["customer_id"] == CUSTOMER


class TestFutureDatedTransfer:
    def test_future_dated_transfer_is_scheduled(self):
        service = _make_service()
        future_date = (date.today() + timedelta(days=3)).isoformat()
        body = {**_immediate_body(), "execution_date": future_date}
        response = handle_post_transfer(_request(body), service)

        assert response["status"] == 201
        assert response["body"]["status"] == TransferStatus.SCHEDULED.value

    def test_scheduler_executes_due_transfer(self):
        core_banking = InMemoryCoreBankingAdapter(
            accounts={CUSTOMER: [ACC_CHEQUE, ACC_SAVINGS]},
            balances={ACC_CHEQUE: 5_000.0, ACC_SAVINGS: 1_000.0},
        )
        repo = TransferRepository()
        service = TransferService(
            repository=repo,
            core_banking=core_banking,
            config_client=StaticConfigServiceClient(),
            aml_hook=AlwaysAllowAmlHook(),
            notification=CapturingNotificationAdapter(),
            audit_logger=AuditLogger(sink=StringIO()),
        )
        # Schedule for today (will be immediately due)
        today = date.today().isoformat()
        body = {**_immediate_body(ikey="ikey-scheduled"), "execution_date": today}
        handle_post_transfer(_request(body), service)

        processed = service.execute_due_transfers()
        assert len(processed) == 1
        record = repo.find_by_trn(processed[0])
        assert record["status"] == TransferStatus.COMPLETED.value


class TestCancellation:
    def test_cancel_scheduled_transfer(self):
        service = _make_service()
        repo = service._repo
        future_date = (date.today() + timedelta(days=5)).isoformat()
        body = {**_immediate_body(ikey="ikey-cancel"), "execution_date": future_date}
        resp = handle_post_transfer(_request(body), service)
        trn = resp["body"]["trn"]

        cancel_req = {"customer_id": CUSTOMER, "path_params": {"trn": trn}}
        cancel_resp = handle_delete_transfer(cancel_req, service)
        assert cancel_resp["status"] == 200
        assert repo.find_by_trn(trn)["status"] == TransferStatus.CANCELLED.value

    def test_cannot_cancel_completed_transfer(self):
        service = _make_service()
        resp = handle_post_transfer(_request(_immediate_body(ikey="ikey-completed")), service)
        trn = resp["body"]["trn"]

        cancel_req = {"customer_id": CUSTOMER, "path_params": {"trn": trn}}
        cancel_resp = handle_delete_transfer(cancel_req, service)
        assert cancel_resp["status"] == 409


class TestHistory:
    def test_get_transfer_history_pagination(self):
        service = _make_service()
        for i in range(5):
            handle_post_transfer(_request(_immediate_body(10.0, ikey=f"ikey-h{i}")), service)

        history_req = {"customer_id": CUSTOMER, "query_params": {"page": 1, "page_size": 3}}
        resp = handle_get_transfers(history_req, service)
        assert resp["status"] == 200
        assert len(resp["body"]["transfers"]) == 3
        assert resp["body"]["total"] == 5


class TestIdempotency:
    def test_duplicate_idempotency_key_returns_original(self):
        service = _make_service()
        body = _immediate_body(ikey="ikey-dup")
        resp1 = handle_post_transfer(_request(body), service)
        resp2 = handle_post_transfer(_request(body), service)

        assert resp1["body"]["trn"] == resp2["body"]["trn"]
        # Second call should not debit twice
        assert service._core_banking.get_balance(ACC_CHEQUE) == pytest.approx(4_900.0)


class TestValidation:
    def test_insufficient_balance_returns_422(self):
        service = _make_service(balances={ACC_CHEQUE: 50.0, ACC_SAVINGS: 0.0})
        response = handle_post_transfer(_request(_immediate_body(100.0)), service)
        assert response["status"] == 422
        assert "Insufficient balance" in response["body"]["error"]

    def test_per_transaction_limit_returns_422(self):
        service = _make_service(
            balances={ACC_CHEQUE: 200_000.0, ACC_SAVINGS: 0.0},
            config_overrides={CUSTOMER: {"per_transaction_limit": 1_000.0}},
        )
        response = handle_post_transfer(_request(_immediate_body(5_000.0)), service)
        assert response["status"] == 422
        assert "per-transaction limit" in response["body"]["error"]

    def test_daily_limit_returns_422(self):
        service = _make_service(
            balances={ACC_CHEQUE: 200_000.0, ACC_SAVINGS: 0.0},
            config_overrides={CUSTOMER: {"daily_limit": 200.0, "per_transaction_limit": 200_000.0, "high_value_threshold": 500_000.0}},
        )
        # First transfer within limit
        handle_post_transfer(_request(_immediate_body(150.0, ikey="dk1")), service)
        # Second transfer exceeds daily limit
        resp = handle_post_transfer(_request(_immediate_body(100.0, ikey="dk2")), service)
        assert resp["status"] == 422
        assert "daily limit" in resp["body"]["error"]

    def test_step_up_required_returns_428(self):
        service = _make_service(
            balances={ACC_CHEQUE: 200_000.0, ACC_SAVINGS: 0.0},
            config_overrides={CUSTOMER: {"high_value_threshold": 500.0, "per_transaction_limit": 200_000.0, "daily_limit": 500_000.0}},
        )
        response = handle_post_transfer(_request(_immediate_body(1_000.0)), service)
        assert response["status"] == 428
        assert response["headers"]["X-Step-Up-Required"] == "true"

    def test_aml_block_returns_422(self):
        service = _make_service(aml=AlwaysBlockAmlHook())
        response = handle_post_transfer(_request(_immediate_body()), service)
        assert response["status"] == 422
        assert "compliance" in response["body"]["error"]


class TestOwnershipValidation:
    def test_source_account_not_owned_returns_403(self):
        service = _make_service()
        body = {**_immediate_body(), "source_account_id": ACC_OTHER}
        response = handle_post_transfer(_request(body), service)
        assert response["status"] == 403

    def test_destination_account_not_owned_returns_403(self):
        service = _make_service()
        body = {**_immediate_body(), "destination_account_id": ACC_OTHER}
        response = handle_post_transfer(_request(body), service)
        assert response["status"] == 403
