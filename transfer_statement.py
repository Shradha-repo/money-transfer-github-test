"""Account statements for the Bank Money Transfer Service."""
from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from transfer_service import (BANK_TIMEZONE, TransferError, TransferResult,
                              TransferService, mask)

ZERO = Decimal("0.00")


@dataclass(frozen=True)
class Statement:
    """A summary of one account's transfers for a period."""

    account: str
    start: date
    end: date
    total_sent: Decimal
    total_received: Decimal
    total_fees: Decimal
    transfers: tuple[TransferResult, ...]


class StatementService:
    """Creates statements from completed transfers."""

    def __init__(self, transfer_service: TransferService) -> None:
        self._transfer_service = transfer_service

    def create_statement(self, account_id: str, start: date,
                         end: date) -> Statement:
        """Return a statement for the dates given, including both days."""
        if end < start:
            raise TransferError("INVALID_DATE_RANGE",
                                "End date cannot be before the start date")

        transfers = tuple(
            t for t in self._transfer_service.get_history(account_id)
            if start <= t.created_at.astimezone(BANK_TIMEZONE).date() <= end)
        sent = [t for t in transfers if t.source_id == account_id]
        received = [t for t in transfers if t.target_id == account_id]

        return Statement(
            account=mask(account_id),
            start=start,
            end=end,
            total_sent=sum((t.amount for t in sent), ZERO),
            total_received=sum((t.amount for t in received), ZERO),
            total_fees=sum((t.fee for t in sent), ZERO),
            transfers=transfers,
        )
