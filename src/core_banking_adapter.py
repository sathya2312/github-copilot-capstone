"""
Core Banking Adapter — interface to the external ledger API.

Production implementations replace this stub with real HTTP calls.
All methods raise NotImplementedError in the base class to enforce
subclass implementation.
"""

from __future__ import annotations


class CoreBankingAdapter:
    """
    Interface adapter for the core banking / ledger system.

    Methods:
        list_accounts(customer_id) -> list[str]
        get_balance(account_id)    -> float
        submit_transfer(...)       -> None
    """

    def list_accounts(self, customer_id: str) -> list[str]:
        """Return a list of account IDs owned by the given customer."""
        raise NotImplementedError

    def get_balance(self, account_id: str) -> float:
        """Return the current available balance for the given account."""
        raise NotImplementedError

    def submit_transfer(
        self,
        *,
        debit_account: str,
        credit_account: str,
        amount: float,
        currency: str,
        reference: str,
    ) -> None:
        """
        Submit an atomic debit+credit instruction to the ledger.

        Raises an exception if the ledger rejects the instruction.
        The caller must handle the exception and mark the transfer FAILED.
        """
        raise NotImplementedError


class InMemoryCoreBankingAdapter(CoreBankingAdapter):
    """
    Deterministic in-memory stub for unit tests and local development.

    Initialise with:
        accounts: dict mapping customer_id -> list[account_id]
        balances: dict mapping account_id  -> float
    """

    def __init__(self, accounts: dict[str, list[str]], balances: dict[str, float]) -> None:
        self._accounts = accounts
        self._balances = dict(balances)  # copy so tests don't share state

    def list_accounts(self, customer_id: str) -> list[str]:
        return list(self._accounts.get(customer_id, []))

    def get_balance(self, account_id: str) -> float:
        if account_id not in self._balances:
            raise LookupError(f"Account {account_id} not found in core banking stub.")
        return self._balances[account_id]

    def submit_transfer(
        self,
        *,
        debit_account: str,
        credit_account: str,
        amount: float,
        currency: str,
        reference: str,
    ) -> None:
        if debit_account not in self._balances:
            raise LookupError(f"Debit account {debit_account} not found.")
        if credit_account not in self._balances:
            raise LookupError(f"Credit account {credit_account} not found.")
        if self._balances[debit_account] < amount:
            raise ValueError("Insufficient balance in core banking stub.")
        self._balances[debit_account] -= amount
        self._balances[credit_account] += amount
