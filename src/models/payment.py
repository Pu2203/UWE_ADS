from __future__ import annotations

from datetime import date
from decimal import Decimal


class Payment:
    def __init__(
        self,
        payment_id: int,
        payment_date: date,
        amount: Decimal,
        payment_method: str,
        payment_status: str,
        reference_no: str | None,
    ) -> None:
        self._payment_id = payment_id
        self._payment_date = payment_date
        self._amount = amount
        self._payment_method = payment_method
        self._payment_status = payment_status
        self._reference_no = reference_no

    def validate_amount(self) -> bool:
        return self._amount > 0

    def record_payment(self) -> bool:
        if not self.validate_amount():
            self._payment_status = "FAILED"
            return False
        self._payment_status = "SUCCESS"
        return True
