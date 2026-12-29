"""Bank Money Transfer Service.

Implements the rules in business_requirements.md and technical_requirements.md.
"""
import logging
import threading
import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from decimal import Decimal, ROUND_HALF_UP
from typing import Callable, Optional

logger = logging.getLogger("transfer_service")

BANK_TIMEZONE = timezone(timedelta(hours=5, minutes=30))  # India Standard Time
MIN_AMOUNT = Decimal("1.00")
MAX_AMOUNT = Decimal("50000.00")
DAILY_LIMIT = Decimal("50000.00")
FEE_FREE_LIMIT = Decimal("10000.00")
FEE_RATE = Decimal("0.005")
CENT = Decimal("0.01")
MAX_NOTE_LENGTH = 100


class TransferError(Exception):
    """A business rule failure with a machine-readable code."""

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code


@dataclass
class Account:
    """A customer account held in memory."""

    account_id: str
    balance: Decimal
    frozen: bool = False


@dataclass(frozen=True)
class TransferResult:
    """An immutable record of one successful transfer."""

    reference: str
    source_id: str
    target_id: str
    amount: Decimal
    fee: Decimal
    sender_balance: Decimal
    note: str
    created_at: datetime


def mask(account_id: str) -> str:
    """Hide all but the last 4 characters of an account ID."""
    return "****" + account_id[-4:]


def bank_now() -> datetime:
    """Return the current time in the bank's time zone."""
    return datetime.now(BANK_TIMEZONE)


class TransferService:
    """Validates and executes transfers between accounts."""

    def __init__(self, accounts: list[Account],
                 clock: Callable[[], datetime] = bank_now):
        self._accounts = {a.account_id: a for a in accounts}
        self._clock = clock
        self._history: list[TransferResult] = []
        self._processed: dict[str, TransferResult] = {}
        self._lock = threading.Lock()

    def transfer(self, source_id: str, target_id: str, amount: Decimal,
                 idempotency_key: str, note: str = "") -> TransferResult:
        """Move money between two accounts and return the transfer record."""
        with self._lock:
            try:
                return self._execute(source_id, target_id, amount,
                                     idempotency_key, note)
            except TransferError as error:
                logger.warning("Transfer rejected: %s from %s to %s",
                               error.code, mask(source_id), mask(target_id))
                raise

    def get_balance(self, account_id: str) -> Decimal:
        """Return the current balance of an account."""
        with self._lock:
            return self._get_account(account_id).balance

    def get_history(self, account_id: str) -> list[TransferResult]:
        """Return the account's successful transfers, newest first."""
        with self._lock:
            self._get_account(account_id)
            return [t for t in reversed(self._history)
                    if account_id in (t.source_id, t.target_id)]

    def _execute(self, source_id: str, target_id: str, amount: Decimal,
                 idempotency_key: str, note: str) -> TransferResult:
        if not idempotency_key.strip():
            raise TransferError("INVALID_KEY", "Idempotency key is required")
        previous = self._find_previous(source_id, target_id, amount,
                                       idempotency_key, note)
        if previous is not None:
            return previous

        self._validate_amount(amount)
        source = self._get_account(source_id)
        target = self._get_account(target_id)
        now = self._clock()
        self._validate_rules(source, target, amount, note, now)
        fee = self._calculate_fee(amount)
        if source.balance < amount + fee:
            raise TransferError("INSUFFICIENT_FUNDS",
                                "Balance does not cover the amount and fee")

        source.balance -= amount + fee
        target.balance += amount
        result = TransferResult(str(uuid.uuid4()), source_id, target_id,
                                amount, fee, source.balance, note, now)
        self._history.append(result)
        self._processed[idempotency_key] = result
        logger.info("Transfer %s completed from %s to %s", result.reference,
                    mask(source_id), mask(target_id))
        return result

    def _find_previous(self, source_id: str, target_id: str, amount: Decimal,
                       idempotency_key: str,
                       note: str) -> Optional[TransferResult]:
        previous = self._processed.get(idempotency_key)
        if previous is None:
            return None
        if (previous.source_id, previous.target_id, previous.amount,
                previous.note) != (source_id, target_id, amount, note):
            raise TransferError("IDEMPOTENCY_CONFLICT",
                                "Key was already used for another transfer")
        return previous

    def _get_account(self, account_id: str) -> Account:
        if account_id not in self._accounts:
            raise TransferError("ACCOUNT_NOT_FOUND", "Account does not exist")
        return self._accounts[account_id]

    def _validate_amount(self, amount: Decimal) -> None:
        if not isinstance(amount, Decimal) or not amount.is_finite():
            raise TransferError("INVALID_AMOUNT", "Amount must be a Decimal")
        if amount < MIN_AMOUNT or amount > MAX_AMOUNT:
            raise TransferError("INVALID_AMOUNT", "Amount is out of range")
        if amount != amount.quantize(CENT):
            raise TransferError("INVALID_AMOUNT",
                                "Amount has more than 2 decimal places")

    def _validate_rules(self, source: Account, target: Account,
                        amount: Decimal, note: str, now: datetime) -> None:
        if source.account_id == target.account_id:
            raise TransferError("SAME_ACCOUNT", "Accounts must be different")
        if len(note) > MAX_NOTE_LENGTH:
            raise TransferError("NOTE_TOO_LONG", "Note is too long")
        if source.frozen or target.frozen:
            raise TransferError("ACCOUNT_FROZEN", "Account is frozen")
        if self._sent_on_day(source.account_id, now) + amount > DAILY_LIMIT:
            raise TransferError("DAILY_LIMIT_EXCEEDED", "Daily limit exceeded")

    def _sent_on_day(self, account_id: str, now: datetime) -> Decimal:
        today = now.astimezone(BANK_TIMEZONE).date()
        return sum((t.amount for t in self._history
                    if t.source_id == account_id
                    and t.created_at.astimezone(BANK_TIMEZONE).date() == today),
                   Decimal("0.00"))

    def _calculate_fee(self, amount: Decimal) -> Decimal:
        if amount <= FEE_FREE_LIMIT:
            return Decimal("0.00")
        return (amount * FEE_RATE).quantize(CENT, rounding=ROUND_HALF_UP)
