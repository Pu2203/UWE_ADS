# Author: Suyog Thapa - 24004906

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from src.core.exceptions import NotFoundError, OperationNotAllowedError, ValidationError
from src.database.session_manager import get_session
from src.repositories.lease_repository import LeaseRecord
from src.repositories.lease_repository import LeaseRepository


@dataclass
class LeaseData:
	tenant_id: int
	apartment_id: int
	start_date: date
	end_date: date
	monthly_rent: Decimal
	deposit_amount: Decimal = Decimal("0.00")
	minimum_tenancy_months: int = 0
	bills_included: bool = False
	lease_status: str = "PENDING"
	available_from: date | None = None


@dataclass
class LeaseRow:
	id: int
	tenant_id: int
	apartment_id: int
	start_date: date
	end_date: date
	monthly_rent: Decimal
	deposit_amount: Decimal
	lease_status: str


@dataclass
class EarlyTerminationResult:
	lease_id: int
	notice_date: date
	termination_date: date
	penalty_amount: Decimal
	status: str


class LeaseService:
	def create_lease(self, data: LeaseData) -> int:
		if data.end_date <= data.start_date:
			raise ValidationError("Lease end date must be after start date.")
		if data.monthly_rent <= 0:
			raise ValidationError("Monthly rent must be greater than zero.")
		if data.deposit_amount < 0:
			raise ValidationError("Deposit amount cannot be negative.")
		if data.minimum_tenancy_months < 0:
			raise ValidationError("Minimum tenancy months cannot be negative.")

		with get_session() as session:
			repo = LeaseRepository(session)

			if not repo.tenant_exists(data.tenant_id):
				raise NotFoundError(f"Tenant {data.tenant_id} not found")

			apartment_status = repo.get_apartment_status(data.apartment_id)
			if apartment_status is None:
				raise NotFoundError(f"Apartment {data.apartment_id} not found")
			if apartment_status != "AVAILABLE":
				raise OperationNotAllowedError(
					"Apartment is not available for assignment."
				)

			active = repo.get_active_lease_for_apartment(data.apartment_id)
			if active is not None:
				raise OperationNotAllowedError(
					"This apartment already has an active lease."
				)

			lease_id = repo.create(
				tenant_id=data.tenant_id,
				apartment_id=data.apartment_id,
				start_date=data.start_date,
				end_date=data.end_date,
				monthly_rent=float(data.monthly_rent),
				deposit_amount=float(data.deposit_amount),
				minimum_tenancy_months=data.minimum_tenancy_months,
				bills_included=data.bills_included,
				lease_status=data.lease_status,
				available_from=data.available_from,
			)

			if data.lease_status == "ACTIVE":
				repo.update_apartment_status(data.apartment_id, "OCCUPIED")

			return lease_id

	def activate_lease(self, lease_id: int) -> None:
		with get_session() as session:
			repo = LeaseRepository(session)
			lease = repo.get_by_id(lease_id)
			if lease is None:
				raise NotFoundError(f"Lease {lease_id} not found")

			if lease.lease_status == "ACTIVE":
				return
			if lease.lease_status in {"ENDED", "TERMINATED"}:
				raise OperationNotAllowedError(
					"Cannot activate a lease that has already ended."
				)

			other_active = repo.get_active_lease_for_apartment(
				lease.apartment_id,
				exclude_lease_id=lease.id,
			)
			if other_active is not None:
				raise OperationNotAllowedError(
					"Apartment already has another active lease."
				)

			repo.update_status(lease_id, "ACTIVE")
			repo.update_apartment_status(lease.apartment_id, "OCCUPIED")

	def calculate_early_termination_penalty(self, monthly_rent: Decimal) -> Decimal:
		if monthly_rent < 0:
			raise ValidationError("Monthly rent cannot be negative.")
		return (monthly_rent * Decimal("0.05")).quantize(Decimal("0.01"))

	def validate_early_termination_notice(
		self,
		notice_date: date,
		termination_date: date,
	) -> None:
		if termination_date <= notice_date:
			raise ValidationError("Termination date must be after notice date.")

		days_notice = (termination_date - notice_date).days
		if days_notice < 30:
			raise OperationNotAllowedError(
				"Early termination requires at least 1 month notice."
			)

	def request_early_termination(
		self,
		lease_id: int,
		notice_date: date,
		termination_date: date,
	) -> EarlyTerminationResult:
		with get_session() as session:
			repo = LeaseRepository(session)
			lease = repo.get_by_id(lease_id)

			if lease is None:
				raise NotFoundError(f"Lease {lease_id} not found")

			if lease.lease_status != "ACTIVE":
				raise OperationNotAllowedError(
					"Only active leases can be terminated early."
				)

			self.validate_early_termination_notice(notice_date, termination_date)

			penalty_amount = self.calculate_early_termination_penalty(
				Decimal(str(lease.monthly_rent))
			)

			repo.update_status(lease_id, "TERMINATED")

			remaining_active = repo.get_active_lease_for_apartment(
				lease.apartment_id,
				exclude_lease_id=lease.id,
			)
			if remaining_active is None:
				repo.update_apartment_status(lease.apartment_id, "AVAILABLE")

			return EarlyTerminationResult(
				lease_id=lease.id,
				notice_date=notice_date,
				termination_date=termination_date,
				penalty_amount=penalty_amount,
				status="TERMINATED",
			)

	def end_lease(self, lease_id: int, terminated: bool = False) -> None:
		with get_session() as session:
			repo = LeaseRepository(session)
			lease = repo.get_by_id(lease_id)
			if lease is None:
				raise NotFoundError(f"Lease {lease_id} not found")

			target_status = "TERMINATED" if terminated else "ENDED"
			if lease.lease_status in {"ENDED", "TERMINATED"}:
				return

			repo.update_status(lease_id, target_status)

			remaining_active = repo.get_active_lease_for_apartment(
				lease.apartment_id,
				exclude_lease_id=lease.id,
			)
			if remaining_active is None:
				repo.update_apartment_status(lease.apartment_id, "AVAILABLE")

	def get_active_lease_for_apartment(self, apartment_id: int) -> LeaseRow | None:
		with get_session() as session:
			repo = LeaseRepository(session)
			lease = repo.get_active_lease_for_apartment(apartment_id)
			if lease is None:
				return None
			return self._to_row(lease)

	def list_leases(
		self,
		tenant_id: int | None = None,
		apartment_id: int | None = None,
		lease_status: str | None = None,
	) -> list[LeaseRow]:
		with get_session() as session:
			repo = LeaseRepository(session)
			records = repo.list_leases(
				tenant_id=tenant_id,
				apartment_id=apartment_id,
				lease_status=lease_status,
			)
			return [self._to_row(record) for record in records]

	@staticmethod
	def _to_row(record: LeaseRecord) -> LeaseRow:
		return LeaseRow(
			id=record.id,
			tenant_id=record.tenant_id,
			apartment_id=record.apartment_id,
			start_date=record.start_date,
			end_date=record.end_date,
			monthly_rent=Decimal(str(record.monthly_rent)),
			deposit_amount=Decimal(str(record.deposit_amount)),
			lease_status=record.lease_status,
		)