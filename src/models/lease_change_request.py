from __future__ import annotations

from datetime import date


class LeaseChangeRequest:
    REQUESTED = "REQUESTED"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    FULFILLED = "FULFILLED"

    def __init__(
        self,
        request_id: int,
        lease_id: int,
        tenant_id: int,
        request_type: str,
        proposed_move_out_date: date | None = None,
        approved_by_employee_id: int | None = None,
        notes: str | None = None,
        request_status: str = REQUESTED,
    ) -> None:
        self._request_id = request_id
        self._lease_id = lease_id
        self._tenant_id = tenant_id
        self._request_type = request_type
        self._request_status = request_status
        self._proposed_move_out_date = proposed_move_out_date
        self._approved_by_employee_id = approved_by_employee_id
        self._notes = notes

    def approve(self, approved_by_employee_id: int, notes: str | None = None) -> None:
        self._request_status = self.APPROVED
        self._approved_by_employee_id = approved_by_employee_id
        if notes is not None:
            self._notes = notes

    def reject(self, approved_by_employee_id: int, notes: str | None = None) -> None:
        self._request_status = self.REJECTED
        self._approved_by_employee_id = approved_by_employee_id
        if notes is not None:
            self._notes = notes

    def fulfill(self, notes: str | None = None) -> None:
        self._request_status = self.FULFILLED
        if notes is not None:
            self._notes = notes
