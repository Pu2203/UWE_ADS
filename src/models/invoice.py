from __future__ import annotations

from datetime import date
from decimal import Decimal


class Invoice:
    def __init__(
        self,
        invoice_id: int,
        issue_date: date,
        due_date: date,
        amount: Decimal,
        invoice_status: str,
    ) -> None:
        self._invoice_id = invoice_id
        self._issue_date = issue_date
        self._due_date = due_date
        self._amount = amount
        self._invoice_status = invoice_status

    def mark_paid(self) -> None:
        self._invoice_status = "PAID"

    def generate_receipt(self) -> str:
        return f"RECEIPT-{self._invoice_id}"
