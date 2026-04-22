from __future__ import annotations

from datetime import date
from decimal import Decimal


class Deposit:
    def __init__(self, received_date: date, amount: Decimal, status: str) -> None:
        self._received_date = received_date
        self._amount = amount
        self._status = status

    def record_deposit(self) -> None:
        self._status = "RECEIVED"

    def refund_deposit(self) -> None:
        self._status = "RETURNED"
