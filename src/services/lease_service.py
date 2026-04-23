from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from src.core.exceptions import NotFoundError, OperationNotAllowedError, ValidationError
from src.database.session_manager import get_session
from src.repositories.lease_repository import LeaseChangeRequestRecord
from src.repositories.lease_repository import LeaseRecord
from src.repositories.lease_repository import LeaseRepository
from src.repositories.lease_repository import LeaseTenantRecord


@dataclass
class LeaseData:
	tenant_id: int
	apartment_id: int
	start_date: date
	end_date: date
	monthly_rent: Decimal
	deposit_amount: Decimal = Decimal("0.00")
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
class LeaseTenantRow:
	id: int
	lease_id: int
	tenant_id: int
	is_lead_tenant: bool
	rent_share: Decimal | None


@dataclass
class LeaseChangeRequestRow:
	id: int
	lease_id: int
	tenant_id: int
	request_type: str
	request_status: str
	proposed_move_out_date: date | None
	approved_by_employee_id: int | None
	notes: str | None


class LeaseService:
	WHOLE_TERMINATION = "WHOLE_TERMINATION"
	TENANT_WITHDRAWAL_REPLACEMENT_REQUIRED = "TENANT_WITHDRAWAL_REPLACEMENT_REQUIRED"
	REQUESTED = "REQUESTED"
	APPROVED = "APPROVED"
	REJECTED = "REJECTED"
	FULFILLED = "FULFILLED"

	def create_lease(self, data: LeaseData) -> int:
		if data.end_date <= data.start_date:
			raise ValidationError("Lease end date must be after start date.")
		if data.deposit_amount < 0:
			raise ValidationError("Deposit amount cannot be negative.")

		with get_session() as session:
			repo = LeaseRepository(session)

			if not repo.tenant_exists(data.tenant_id):
				raise NotFoundError(f"Tenant {data.tenant_id} not found")

			apartment_status = repo.get_apartment_status(data.apartment_id)
			if apartment_status is None:
				raise NotFoundError(f"Apartment {data.apartment_id} not found")
			if apartment_status in {"MAINTENANCE", "INACTIVE"}:
				raise OperationNotAllowedError("Apartment is not available for assignment.")

			if repo.tenant_has_active_lease(data.tenant_id):
				raise OperationNotAllowedError(
					"A tenant can only have one active lease at a time."
				)

			if data.lease_status == "ACTIVE":
				active = repo.get_active_lease_for_apartment(data.apartment_id)
				if active is not None:
					raise OperationNotAllowedError(
						"A flat can only have one active lease agreement at a time."
					)

			apartment_monthly_rent = repo.get_apartment_monthly_rent(data.apartment_id)
			if apartment_monthly_rent is None:
				raise NotFoundError(f"Monthly rent not found for apartment {data.apartment_id}")
			lease_monthly_rent = Decimal(str(apartment_monthly_rent))
			if lease_monthly_rent < 0:
				raise ValidationError("Apartment monthly rent cannot be negative.")

			lease_id = repo.create(
				tenant_id=data.tenant_id,
				apartment_id=data.apartment_id,
				start_date=data.start_date,
				end_date=data.end_date,
				monthly_rent=float(lease_monthly_rent),
				deposit_amount=float(data.deposit_amount),
				bills_included=data.bills_included,
				lease_status=data.lease_status,
				available_from=data.available_from,
			)
			repo.add_lease_tenant(lease_id=lease_id, tenant_id=data.tenant_id, is_lead_tenant=True)

			if data.lease_status == "ACTIVE":
				self._sync_apartment_status(repo, data.apartment_id, has_active_lease=True)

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
				raise OperationNotAllowedError("Cannot activate a lease that has already ended.")

			apartment_status = repo.get_apartment_status(lease.apartment_id)
			if apartment_status is None:
				raise NotFoundError(f"Apartment {lease.apartment_id} not found")
			if apartment_status in {"MAINTENANCE", "INACTIVE"}:
				raise OperationNotAllowedError("Apartment is not available for assignment.")

			other_active = repo.get_active_lease_for_apartment(
				lease.apartment_id,
				exclude_lease_id=lease.id,
			)
			if other_active is not None:
				raise OperationNotAllowedError(
					"A flat can only have one active lease agreement at a time."
				)

			self._ensure_lead_tenant_assignment(repo, lease)
			tenant_ids = {item.tenant_id for item in repo.list_lease_tenants(lease.id)}
			for tenant_id in tenant_ids:
				if repo.tenant_has_active_lease(tenant_id, exclude_lease_id=lease.id):
					raise OperationNotAllowedError(
						"A tenant can only have one active lease at a time."
					)

			repo.update_status(lease_id, "ACTIVE")
			self._sync_apartment_status(repo, lease.apartment_id, has_active_lease=True)

	def end_lease(
		self,
		lease_id: int,
		terminated: bool = False,
		move_out_date: date | None = None,
	) -> None:
		with get_session() as session:
			repo = LeaseRepository(session)
			lease = repo.get_by_id(lease_id)
			if lease is None:
				raise NotFoundError(f"Lease {lease_id} not found")

			target_status = "TERMINATED" if terminated else "ENDED"
			if lease.lease_status in {"ENDED", "TERMINATED"}:
				return

			repo.update_status(lease_id, target_status)

			if move_out_date is not None:
				repo.set_available_from(lease_id, move_out_date)
			else:
				repo.set_available_from(lease_id, None)

			if terminated and move_out_date is not None and move_out_date > date.today():
				# Keep occupied until move-out date.
				self._sync_apartment_status(repo, lease.apartment_id, has_active_lease=True)
				return

			remaining_active = repo.count_active_leases(
				lease.apartment_id,
				exclude_lease_id=lease.id,
			)
			self._sync_apartment_status(
				repo,
				lease.apartment_id,
				has_active_lease=remaining_active > 0,
			)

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

	def get_lease_by_id(self, lease_id: int) -> LeaseRow | None:
		with get_session() as session:
			repo = LeaseRepository(session)
			record = repo.get_by_id(lease_id)
			if record is None:
				return None
			return self._to_row(record)

	def list_lease_tenants(self, lease_id: int) -> list[LeaseTenantRow]:
		with get_session() as session:
			repo = LeaseRepository(session)
			lease = repo.get_by_id(lease_id)
			if lease is None:
				raise NotFoundError(f"Lease {lease_id} not found")
			self._ensure_lead_tenant_assignment(repo, lease)
			return [self._to_tenant_row(item) for item in repo.list_lease_tenants(lease_id)]

	def add_tenant_to_lease(
		self,
		lease_id: int,
		tenant_id: int,
		rent_share: Decimal | None = None,
		as_lead_tenant: bool = False,
	) -> int:
		if rent_share is not None and rent_share < 0:
			raise ValidationError("Rent share cannot be negative.")

		with get_session() as session:
			repo = LeaseRepository(session)
			lease = repo.get_by_id(lease_id)
			if lease is None:
				raise NotFoundError(f"Lease {lease_id} not found")
			if lease.lease_status in {"ENDED", "TERMINATED"}:
				raise OperationNotAllowedError("Cannot add tenant to a lease that has already ended.")

			if not repo.tenant_exists(tenant_id):
				raise NotFoundError(f"Tenant {tenant_id} not found")

			self._ensure_lead_tenant_assignment(repo, lease)

			if repo.lease_has_tenant(lease_id, tenant_id):
				raise OperationNotAllowedError("Tenant is already part of this lease.")
			if lease.lease_status == "ACTIVE":
				if repo.tenant_has_active_lease(tenant_id, exclude_lease_id=lease_id):
					raise OperationNotAllowedError(
						"A tenant can only have one active lease at a time."
					)

			max_tenants = self._get_apartment_max_tenants(repo, lease.apartment_id)
			current_tenants = repo.get_lease_tenant_count(lease_id)
			if current_tenants >= max_tenants:
				raise OperationNotAllowedError("Apartment has reached its maximum tenancy.")

			assignment_id = repo.add_lease_tenant(
				lease_id=lease_id,
				tenant_id=tenant_id,
				is_lead_tenant=as_lead_tenant,
				rent_share=float(rent_share) if rent_share is not None else None,
			)
			if as_lead_tenant:
				repo.set_lead_tenant(lease_id, tenant_id)

			return assignment_id

	def set_lead_tenant(self, lease_id: int, tenant_id: int) -> None:
		with get_session() as session:
			repo = LeaseRepository(session)
			lease = repo.get_by_id(lease_id)
			if lease is None:
				raise NotFoundError(f"Lease {lease_id} not found")
			self._ensure_lead_tenant_assignment(repo, lease)
			if not repo.lease_has_tenant(lease_id, tenant_id):
				raise OperationNotAllowedError("Tenant is not part of this lease.")
			repo.set_lead_tenant(lease_id, tenant_id)

	def update_tenant_rent_share(self, lease_id: int, tenant_id: int, rent_share: Decimal | None) -> None:
		if rent_share is not None and rent_share < 0:
			raise ValidationError("Rent share cannot be negative.")
		with get_session() as session:
			repo = LeaseRepository(session)
			lease = repo.get_by_id(lease_id)
			if lease is None:
				raise NotFoundError(f"Lease {lease_id} not found")
			self._ensure_lead_tenant_assignment(repo, lease)
			if not repo.lease_has_tenant(lease_id, tenant_id):
				raise OperationNotAllowedError("Tenant is not part of this lease.")
			repo.update_tenant_rent_share(
				lease_id=lease_id,
				tenant_id=tenant_id,
				rent_share=float(rent_share) if rent_share is not None else None,
			)

	def submit_whole_tenancy_termination_request(
		self,
		lease_id: int,
		requesting_tenant_ids: list[int],
		proposed_move_out_date: date | None = None,
	) -> list[int]:
		with get_session() as session:
			repo = LeaseRepository(session)
			lease = repo.get_by_id(lease_id)
			if lease is None:
				raise NotFoundError(f"Lease {lease_id} not found")
			if lease.lease_status not in {"PENDING", "ACTIVE"}:
				raise OperationNotAllowedError("Only active or pending tenancy can submit this request.")

			self._ensure_lead_tenant_assignment(repo, lease)
			lease_tenants = repo.list_lease_tenants(lease_id)
			lease_tenant_ids = {item.tenant_id for item in lease_tenants}
			requested_ids = {int(item) for item in requesting_tenant_ids}
			if lease_tenant_ids != requested_ids:
				raise ValidationError("Whole tenancy termination requires all joint tenants to request.")

			request_ids: list[int] = []
			for tenant_id in sorted(requested_ids):
				request_ids.append(
					repo.create_change_request(
						lease_id=lease_id,
						tenant_id=tenant_id,
						request_type=self.WHOLE_TERMINATION,
						request_status=self.REQUESTED,
						proposed_move_out_date=proposed_move_out_date,
					)
				)
			return request_ids

	def approve_whole_tenancy_termination(
		self,
		lease_id: int,
		approved_by_employee_id: int,
		move_out_date: date | None = None,
	) -> Decimal:
		with get_session() as session:
			repo = LeaseRepository(session)
			lease = repo.get_by_id(lease_id)
			if lease is None:
				raise NotFoundError(f"Lease {lease_id} not found")

			self._ensure_lead_tenant_assignment(repo, lease)
			lease_tenant_ids = {item.tenant_id for item in repo.list_lease_tenants(lease_id)}
			requests = repo.list_change_requests(
				lease_id=lease_id,
				request_type=self.WHOLE_TERMINATION,
				request_status=self.REQUESTED,
			)
			request_tenant_ids = {item.tenant_id for item in requests}
			if lease_tenant_ids != request_tenant_ids:
				raise OperationNotAllowedError(
					"All joint tenants must submit a whole termination request before approval."
				)

			for request in requests:
				repo.update_change_request_status(
					request_id=request.id,
					request_status=self.APPROVED,
					approved_by_employee_id=approved_by_employee_id,
				)

			penalty = Decimal(str(lease.monthly_rent)) * Decimal("0.05")
			self.end_lease(
				lease_id=lease_id,
				terminated=True,
				move_out_date=move_out_date,
			)
			return penalty

	def submit_tenant_withdrawal_request(
		self,
		lease_id: int,
		tenant_id: int,
		proposed_move_out_date: date | None = None,
	) -> int:
		with get_session() as session:
			repo = LeaseRepository(session)
			lease = repo.get_by_id(lease_id)
			if lease is None:
				raise NotFoundError(f"Lease {lease_id} not found")
			if lease.lease_status not in {"PENDING", "ACTIVE"}:
				raise OperationNotAllowedError("Only active or pending tenancy can submit this request.")

			self._ensure_lead_tenant_assignment(repo, lease)
			if not repo.lease_has_tenant(lease_id, tenant_id):
				raise OperationNotAllowedError("Tenant is not part of this lease.")
			if repo.get_lease_tenant_count(lease_id) <= 1:
				raise OperationNotAllowedError(
					"Use whole tenancy termination for sole tenancy."
				)
			existing_requests = repo.list_change_requests(
				lease_id=lease_id,
				request_type=self.TENANT_WITHDRAWAL_REPLACEMENT_REQUIRED,
				request_status=self.REQUESTED,
			)
			if any(item.tenant_id == tenant_id for item in existing_requests):
				raise OperationNotAllowedError(
					"A pending tenant termination request already exists for this tenant."
				)

			return repo.create_change_request(
				lease_id=lease_id,
				tenant_id=tenant_id,
				request_type=self.TENANT_WITHDRAWAL_REPLACEMENT_REQUIRED,
				request_status=self.REQUESTED,
				proposed_move_out_date=proposed_move_out_date,
				notes="Tenant Withdrawal / Tenant Replacement Required",
			)

	def terminate_tenant_from_joint_lease(
		self,
		lease_id: int,
		tenant_id: int,
	) -> None:
		with get_session() as session:
			repo = LeaseRepository(session)
			lease = repo.get_by_id(lease_id)
			if lease is None:
				raise NotFoundError(f"Lease {lease_id} not found")
			if lease.lease_status not in {"PENDING", "ACTIVE"}:
				raise OperationNotAllowedError("Only active or pending tenancy can remove a tenant.")

			self._ensure_lead_tenant_assignment(repo, lease)
			tenants = repo.list_lease_tenants(lease_id)
			if tenant_id not in {item.tenant_id for item in tenants}:
				raise OperationNotAllowedError("Tenant is not part of this lease.")
			if len(tenants) <= 1:
				raise OperationNotAllowedError("Use whole tenancy termination for sole tenancy.")

			repo.remove_lease_tenant(lease_id=lease_id, tenant_id=tenant_id)
			remaining_tenants = repo.list_lease_tenants(lease_id)
			if not remaining_tenants:
				raise OperationNotAllowedError("Cannot remove the final tenant from the lease.")

			if not any(item.is_lead_tenant for item in remaining_tenants):
				repo.set_lead_tenant(lease_id=lease_id, tenant_id=remaining_tenants[0].tenant_id)
				remaining_tenants = repo.list_lease_tenants(lease_id)

			lead_tenant_id = next(
				(item.tenant_id for item in remaining_tenants if item.is_lead_tenant),
				remaining_tenants[0].tenant_id,
			)
			repo.update_primary_tenant(lease_id=lease_id, tenant_id=lead_tenant_id)

			withdrawal_requests = repo.list_change_requests(
				lease_id=lease_id,
				request_type=self.TENANT_WITHDRAWAL_REPLACEMENT_REQUIRED,
				request_status=self.REQUESTED,
			)
			for request in withdrawal_requests:
				if request.tenant_id == tenant_id:
					repo.update_change_request_status(
						request_id=request.id,
						request_status=self.FULFILLED,
					)

	def replace_withdrawn_tenant(
		self,
		lease_id: int,
		leaving_tenant_id: int,
		new_tenant_id: int,
		new_rent_share: Decimal | None = None,
	) -> int:
		if new_rent_share is not None and new_rent_share < 0:
			raise ValidationError("Rent share cannot be negative.")

		with get_session() as session:
			repo = LeaseRepository(session)
			lease = repo.get_by_id(lease_id)
			if lease is None:
				raise NotFoundError(f"Lease {lease_id} not found")

			self._ensure_lead_tenant_assignment(repo, lease)
			tenants = repo.list_lease_tenants(lease_id)
			if leaving_tenant_id not in {item.tenant_id for item in tenants}:
				raise OperationNotAllowedError("Leaving tenant is not part of this lease.")
			if not repo.tenant_exists(new_tenant_id):
				raise NotFoundError(f"Tenant {new_tenant_id} not found")
			if repo.lease_has_tenant(lease_id, new_tenant_id):
				raise OperationNotAllowedError("New tenant is already part of this lease.")
			if lease.lease_status == "ACTIVE":
				if repo.tenant_has_active_lease(new_tenant_id, exclude_lease_id=lease_id):
					raise OperationNotAllowedError(
						"A tenant can only have one active lease at a time."
					)

			leaving_is_lead = any(
				item.tenant_id == leaving_tenant_id and item.is_lead_tenant
				for item in tenants
			)
			repo.remove_lease_tenant(lease_id=lease_id, tenant_id=leaving_tenant_id)
			new_assignment_id = repo.add_lease_tenant(
				lease_id=lease_id,
				tenant_id=new_tenant_id,
				is_lead_tenant=leaving_is_lead,
				rent_share=float(new_rent_share) if new_rent_share is not None else None,
			)
			if leaving_is_lead:
				repo.set_lead_tenant(lease_id=lease_id, tenant_id=new_tenant_id)
			updated_tenants = repo.list_lease_tenants(lease_id)
			lead_tenant_id = next(
				(item.tenant_id for item in updated_tenants if item.is_lead_tenant),
				updated_tenants[0].tenant_id,
			)
			repo.update_primary_tenant(lease_id=lease_id, tenant_id=lead_tenant_id)

			withdrawal_requests = repo.list_change_requests(
				lease_id=lease_id,
				request_type=self.TENANT_WITHDRAWAL_REPLACEMENT_REQUIRED,
				request_status=self.REQUESTED,
			)
			for request in withdrawal_requests:
				if request.tenant_id == leaving_tenant_id:
					repo.update_change_request_status(
						request_id=request.id,
						request_status=self.FULFILLED,
					)

			return new_assignment_id

	def list_change_requests(
		self,
		lease_id: int,
		request_type: str | None = None,
		request_status: str | None = None,
	) -> list[LeaseChangeRequestRow]:
		with get_session() as session:
			repo = LeaseRepository(session)
			lease = repo.get_by_id(lease_id)
			if lease is None:
				raise NotFoundError(f"Lease {lease_id} not found")
			records = repo.list_change_requests(
				lease_id=lease_id,
				request_type=request_type,
				request_status=request_status,
			)
			return [self._to_change_request_row(item) for item in records]

	def end_tenancy_after_withdrawal_review(
		self,
		lease_id: int,
		approved_by_employee_id: int,
		move_out_date: date | None = None,
	) -> Decimal:
		with get_session() as session:
			repo = LeaseRepository(session)
			lease = repo.get_by_id(lease_id)
			if lease is None:
				raise NotFoundError(f"Lease {lease_id} not found")

			requests = repo.list_change_requests(
				lease_id=lease_id,
				request_type=self.TENANT_WITHDRAWAL_REPLACEMENT_REQUIRED,
				request_status=self.REQUESTED,
			)
			if not requests:
				raise OperationNotAllowedError(
					"No pending tenant-withdrawal request found for this lease."
				)
			for request in requests:
				repo.update_change_request_status(
					request_id=request.id,
					request_status=self.APPROVED,
					approved_by_employee_id=approved_by_employee_id,
				)

			penalty = Decimal(str(lease.monthly_rent)) * Decimal("0.05")
			self.end_lease(lease_id=lease_id, terminated=True, move_out_date=move_out_date)
			return penalty

	def _ensure_lead_tenant_assignment(self, repo: LeaseRepository, lease: LeaseRecord) -> None:
		if repo.get_lease_tenant_count(lease.id) == 0:
			repo.add_lease_tenant(
				lease_id=lease.id,
				tenant_id=lease.tenant_id,
				is_lead_tenant=True,
			)
			return
		tenants = repo.list_lease_tenants(lease.id)
		if any(item.is_lead_tenant for item in tenants):
			return
		if any(item.tenant_id == lease.tenant_id for item in tenants):
			repo.set_lead_tenant(lease.id, lease.tenant_id)
		else:
			repo.set_lead_tenant(lease.id, tenants[0].tenant_id)

	def _get_apartment_max_tenants(self, repo: LeaseRepository, apartment_id: int) -> int:
		max_tenants = repo.get_apartment_max_tenants(apartment_id)
		if max_tenants is None:
			raise NotFoundError(f"Apartment {apartment_id} not found")
		return int(max_tenants)

	def _sync_apartment_status(
		self,
		repo: LeaseRepository,
		apartment_id: int,
		has_active_lease: bool,
	) -> None:
		current_status = repo.get_apartment_status(apartment_id)
		if current_status is None:
			raise NotFoundError(f"Apartment {apartment_id} not found")
		if current_status in {"MAINTENANCE", "INACTIVE"}:
			return

		target_status = "OCCUPIED" if has_active_lease else "AVAILABLE"
		if current_status != target_status:
			repo.update_apartment_status(apartment_id, target_status)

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

	@staticmethod
	def _to_tenant_row(record: LeaseTenantRecord) -> LeaseTenantRow:
		return LeaseTenantRow(
			id=record.id,
			lease_id=record.lease_id,
			tenant_id=record.tenant_id,
			is_lead_tenant=record.is_lead_tenant,
			rent_share=Decimal(str(record.rent_share)) if record.rent_share is not None else None,
		)

	@staticmethod
	def _to_change_request_row(record: LeaseChangeRequestRecord) -> LeaseChangeRequestRow:
		return LeaseChangeRequestRow(
			id=record.id,
			lease_id=record.lease_id,
			tenant_id=record.tenant_id,
			request_type=record.request_type,
			request_status=record.request_status,
			proposed_move_out_date=record.proposed_move_out_date,
			approved_by_employee_id=record.approved_by_employee_id,
			notes=record.notes,
		)
