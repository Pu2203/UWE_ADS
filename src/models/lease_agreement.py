from __future__ import annotations

from datetime import date
from decimal import Decimal


class LeaseAgreement:
    def __init__(
        self,
        lease_id: int,
        start_date: date,
        end_date: date,
        monthly_rent: Decimal,
        available_from: date | None,
        deposit_amount: Decimal,
        minimum_lease_month: int,
        bills_included: bool,
        lease_status: str,
    ) -> None:
        self._lease_id = lease_id
        self._start_date = start_date
        self._end_date = end_date
        self._monthly_rent = monthly_rent
        self._available_from = available_from
        self._deposit_amount = deposit_amount
        self._minimum_lease_month = minimum_lease_month
        self._bills_included = bills_included
        self._lease_status = lease_status

    def calculate_early_termination_penalty(self) -> Decimal:
        return self._monthly_rent * Decimal("0.05")

    def renew(self, end_date: date) -> None:
        self._end_date = end_date
        self._lease_status = "ACTIVE"

    def terminate(self) -> None:
        self._lease_status = "TERMINATED"
