"""
Transfer API — REST endpoint handlers for own-account fund transfers.

Implements:
  GET  /accounts
  POST /transfers
  GET  /transfers
  GET  /transfers/{trn}
  DELETE /transfers/{trn}

Security: JWT customer identity is extracted from a pre-validated header
injected by the API Gateway.  This module never validates tokens itself.
"""

from __future__ import annotations

import json
import uuid
from datetime import date, datetime
from typing import Any

from .transfer_service import (
    StepUpRequiredError,
    TransferService,
)


def _json_response(body: Any, status: int = 200) -> dict:
    """Minimal response envelope used in tests and direct invocation."""
    return {"status": status, "body": body}


def _customer_id_from_request(request: dict) -> str:
    """
    Extract the authenticated customer identifier from the request context.

    The API Gateway injects `X-Customer-Id` after JWT validation.
    Raises ValueError if the header is absent (should never occur in
    production; guard exists for belt-and-suspenders validation).
    """
    customer_id: str | None = request.get("customer_id")
    if not customer_id or not isinstance(customer_id, str):
        raise ValueError("Missing or invalid customer identity in request context.")
    return customer_id


# ---------------------------------------------------------------------------
# GET /accounts
# ---------------------------------------------------------------------------

def handle_get_accounts(request: dict, service: TransferService) -> dict:
    """Return a list of the caller's own accounts with available balances."""
    customer_id = _customer_id_from_request(request)
    accounts = service.get_accounts(customer_id)
    return _json_response({"accounts": accounts})


# ---------------------------------------------------------------------------
# POST /transfers
# ---------------------------------------------------------------------------

def handle_post_transfer(request: dict, service: TransferService) -> dict:
    """
    Initiate an immediate or future-dated own-account fund transfer.

    Expected request body fields:
      source_account_id   : str
      destination_account_id : str
      amount              : float  (> 0)
      currency            : str    (ISO 4217, e.g. "GBP")
      execution_date      : str | None  (ISO 8601 date; None = immediate)
      idempotency_key     : str

    Returns HTTP 428 with X-Step-Up-Required header when step-up auth is
    required for high-value transfers.
    """
    customer_id = _customer_id_from_request(request)
    body: dict = request.get("body", {})

    source_account_id: str = body.get("source_account_id", "")
    destination_account_id: str = body.get("destination_account_id", "")
    amount: float = float(body.get("amount", 0))
    currency: str = body.get("currency", "")
    raw_date: str | None = body.get("execution_date")
    idempotency_key: str = body.get("idempotency_key", "")

    # Basic boundary validation
    if not source_account_id or not destination_account_id:
        return _json_response({"error": "source_account_id and destination_account_id are required."}, 400)
    if amount <= 0:
        return _json_response({"error": "amount must be greater than zero."}, 400)
    if not currency:
        return _json_response({"error": "currency is required."}, 400)
    if not idempotency_key:
        return _json_response({"error": "idempotency_key is required."}, 400)

    execution_date: date | None = None
    if raw_date:
        try:
            execution_date = date.fromisoformat(raw_date)
        except ValueError:
            return _json_response({"error": "execution_date must be a valid ISO 8601 date (YYYY-MM-DD)."}, 400)

    try:
        result = service.initiate_transfer(
            customer_id=customer_id,
            source_account_id=source_account_id,
            destination_account_id=destination_account_id,
            amount=amount,
            currency=currency,
            execution_date=execution_date,
            idempotency_key=idempotency_key,
        )
    except StepUpRequiredError:
        return {
            "status": 428,
            "headers": {"X-Step-Up-Required": "true"},
            "body": {"error": "Step-up authentication required for high-value transfer."},
        }
    except PermissionError as exc:
        return _json_response({"error": str(exc)}, 403)
    except ValueError as exc:
        return _json_response({"error": str(exc)}, 422)

    return _json_response(result, 201)


# ---------------------------------------------------------------------------
# GET /transfers
# ---------------------------------------------------------------------------

def handle_get_transfers(request: dict, service: TransferService) -> dict:
    """Return paginated transfer history for the authenticated customer."""
    customer_id = _customer_id_from_request(request)
    params: dict = request.get("query_params", {})
    page: int = int(params.get("page", 1))
    page_size: int = int(params.get("page_size", 20))

    history = service.get_transfer_history(customer_id, page=page, page_size=page_size)
    return _json_response(history)


# ---------------------------------------------------------------------------
# GET /transfers/{trn}
# ---------------------------------------------------------------------------

def handle_get_transfer(request: dict, service: TransferService) -> dict:
    """Return the status of a single transfer by TRN."""
    customer_id = _customer_id_from_request(request)
    trn: str = request.get("path_params", {}).get("trn", "")
    if not trn:
        return _json_response({"error": "trn path parameter is required."}, 400)

    transfer = service.get_transfer(customer_id, trn)
    if transfer is None:
        return _json_response({"error": "Transfer not found."}, 404)
    return _json_response(transfer)


# ---------------------------------------------------------------------------
# DELETE /transfers/{trn}
# ---------------------------------------------------------------------------

def handle_delete_transfer(request: dict, service: TransferService) -> dict:
    """
    Cancel a SCHEDULED future-dated transfer.

    Returns 403 if the transfer does not belong to the caller, 409 if it
    is not in SCHEDULED state.
    """
    customer_id = _customer_id_from_request(request)
    trn: str = request.get("path_params", {}).get("trn", "")
    if not trn:
        return _json_response({"error": "trn path parameter is required."}, 400)

    try:
        service.cancel_transfer(customer_id, trn)
    except PermissionError as exc:
        return _json_response({"error": str(exc)}, 403)
    except ValueError as exc:
        return _json_response({"error": str(exc)}, 409)
    except LookupError:
        return _json_response({"error": "Transfer not found."}, 404)

    return _json_response({"message": "Transfer cancelled successfully."}, 200)
