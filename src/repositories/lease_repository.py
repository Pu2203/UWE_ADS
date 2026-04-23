from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from sqlalchemy import text
from sqlalchemy.orm import Session


@dataclass
class LeaseRecord:
	id: int
	tenant_id: int
	apartment_id: int
	start_date: date
	end_date: date
	available_from: date | None
	monthly_rent: float
	deposit_amount: float
	bills_included: bool
	lease_status: str


@dataclass
class LeaseTenantRecord:
	id: int
	lease_id: int
	tenant_id: int
	is_lead_tenant: bool
	rent_share: float | None


@dataclass
class LeaseChangeRequestRecord:
	id: int
	lease_id: int
	tenant_id: int
	request_type: str
	request_status: str
	proposed_move_out_date: date | None
	approved_by_employee_id: int | None
	notes: str | None


class LeaseRepository:
	def __init__(self, session: Session) -> None:
		self._session = session

	def tenant_exists(self, tenant_id: int) -> bool:
		row = self._session.execute(
			text("SELECT 1 FROM tenant WHERE id = :id LIMIT 1"),
			{"id": tenant_id},
		).first()
		return row is not None

	def get_apartment_status(self, apartment_id: int) -> str | None:
		row = self._session.execute(
			text("SELECT occupancy_status FROM apartment WHERE id = :id"),
			{"id": apartment_id},
		).first()
		if row is None:
			return None
		return str(row.occupancy_status)

	def get_apartment_monthly_rent(self, apartment_id: int) -> float | None:
		row = self._session.execute(
			text("SELECT monthly_rent FROM apartment WHERE id = :id LIMIT 1"),
			{"id": apartment_id},
		).first()
		if row is None or row.monthly_rent is None:
			return None
		return float(row.monthly_rent)

	def get_apartment_max_tenants(self, apartment_id: int) -> int | None:
		row = self._session.execute(
			text("SELECT max_tenants FROM apartment WHERE id = :id LIMIT 1"),
			{"id": apartment_id},
		).first()
		if row is None or row.max_tenants is None:
			return None
		return int(row.max_tenants)

	def update_apartment_status(self, apartment_id: int, status: str) -> None:
		self._session.execute(
			text("UPDATE apartment SET occupancy_status = :status WHERE id = :id"),
			{"id": apartment_id, "status": status},
		)

	def count_active_leases(
		self,
		apartment_id: int,
		exclude_lease_id: int | None = None,
	) -> int:
		query = (
			"SELECT COUNT(*) AS total "
			"FROM lease_agreement "
			"WHERE apartment_id = :apartment_id AND lease_status = 'ACTIVE' "
		)
		params: dict[str, object] = {"apartment_id": apartment_id}
		if exclude_lease_id is not None:
			query += "AND id <> :exclude_lease_id "
			params["exclude_lease_id"] = exclude_lease_id
		row = self._session.execute(text(query), params).first()
		if row is None or row.total is None:
			return 0
		return int(row.total)

	def tenant_has_assigned_lease_for_apartment(
		self,
		tenant_id: int,
		apartment_id: int,
	) -> bool:
		row = self._session.execute(
			text(
				"SELECT 1 "
				"FROM lease_agreement "
				"WHERE tenant_id = :tenant_id "
				"AND apartment_id = :apartment_id "
				"AND lease_status IN ('ACTIVE', 'PENDING') "
				"LIMIT 1"
			),
			{"tenant_id": tenant_id, "apartment_id": apartment_id},
		).first()
		return row is not None

	def tenant_has_active_lease(
		self,
		tenant_id: int,
		exclude_lease_id: int | None = None,
	) -> bool:
		query = (
			"SELECT 1 "
			"FROM lease_agreement la "
			"WHERE la.lease_status = 'ACTIVE' "
			"AND ("
			"la.tenant_id = :tenant_id "
			"OR EXISTS ("
			"SELECT 1 FROM lease_tenant lt "
			"WHERE lt.lease_id = la.id AND lt.tenant_id = :tenant_id"
			")"
			") "
		)
		params: dict[str, object] = {"tenant_id": tenant_id}
		if exclude_lease_id is not None:
			query += "AND la.id <> :exclude_lease_id "
			params["exclude_lease_id"] = exclude_lease_id
		query += "LIMIT 1"
		row = self._session.execute(text(query), params).first()
		return row is not None

	def set_available_from(self, lease_id: int, available_from: date | None) -> None:
		self._session.execute(
			text("UPDATE lease_agreement SET available_from = :available_from WHERE id = :id"),
			{"available_from": available_from, "id": lease_id},
		)

	def create(
		self,
		tenant_id: int,
		apartment_id: int,
		start_date: date,
		end_date: date,
		monthly_rent: float,
		deposit_amount: float,
		bills_included: bool,
		lease_status: str,
		available_from: date | None = None,
	) -> int:
		self._session.execute(
			text(
				"INSERT INTO lease_agreement "
				"(tenant_id, apartment_id, start_date, end_date, available_from, monthly_rent, deposit_amount, bills_included, lease_status) "
				"VALUES (:tenant_id, :apartment_id, :start_date, :end_date, :available_from, :monthly_rent, :deposit_amount, :bills_included, :lease_status)"
			),
			{
				"tenant_id": tenant_id,
				"apartment_id": apartment_id,
				"start_date": start_date,
				"end_date": end_date,
				"available_from": available_from,
				"monthly_rent": monthly_rent,
				"deposit_amount": deposit_amount,
				"bills_included": bills_included,
				"lease_status": lease_status,
			},
		)
		lease_id = self._session.execute(text("SELECT LAST_INSERT_ID() AS id")).scalar_one()
		return int(lease_id)

	def get_by_id(self, lease_id: int) -> LeaseRecord | None:
		row = self._session.execute(
			text(
				"SELECT id, tenant_id, apartment_id, start_date, end_date, available_from, monthly_rent, deposit_amount, bills_included, lease_status "
				"FROM lease_agreement WHERE id = :id"
			),
			{"id": lease_id},
		).first()
		if row is None:
			return None
		return LeaseRecord(
			id=int(row.id),
			tenant_id=int(row.tenant_id),
			apartment_id=int(row.apartment_id),
			start_date=row.start_date,
			end_date=row.end_date,
			available_from=row.available_from,
			monthly_rent=float(row.monthly_rent),
			deposit_amount=float(row.deposit_amount),
			bills_included=bool(row.bills_included),
			lease_status=str(row.lease_status),
		)

	def update_status(self, lease_id: int, lease_status: str) -> None:
		self._session.execute(
			text("UPDATE lease_agreement SET lease_status = :status WHERE id = :id"),
			{"id": lease_id, "status": lease_status},
		)

	def update_primary_tenant(self, lease_id: int, tenant_id: int) -> None:
		self._session.execute(
			text("UPDATE lease_agreement SET tenant_id = :tenant_id WHERE id = :id"),
			{"id": lease_id, "tenant_id": tenant_id},
		)

	def get_active_lease_for_apartment(
		self,
		apartment_id: int,
		exclude_lease_id: int | None = None,
	) -> LeaseRecord | None:
		query = (
			"SELECT id, tenant_id, apartment_id, start_date, end_date, available_from, monthly_rent, deposit_amount, bills_included, lease_status "
			"FROM lease_agreement "
			"WHERE apartment_id = :apartment_id AND lease_status = 'ACTIVE' "
		)
		params: dict[str, object] = {"apartment_id": apartment_id}
		if exclude_lease_id is not None:
			query += "AND id <> :exclude_lease_id "
			params["exclude_lease_id"] = exclude_lease_id
		query += "ORDER BY id DESC LIMIT 1"
		row = self._session.execute(text(query), params).first()
		if row is None:
			return None
		return LeaseRecord(
			id=int(row.id),
			tenant_id=int(row.tenant_id),
			apartment_id=int(row.apartment_id),
			start_date=row.start_date,
			end_date=row.end_date,
			available_from=row.available_from,
			monthly_rent=float(row.monthly_rent),
			deposit_amount=float(row.deposit_amount),
			bills_included=bool(row.bills_included),
			lease_status=str(row.lease_status),
		)

	def list_leases(
		self,
		tenant_id: int | None = None,
		apartment_id: int | None = None,
		lease_status: str | None = None,
	) -> list[LeaseRecord]:
		query = (
			"SELECT id, tenant_id, apartment_id, start_date, end_date, available_from, monthly_rent, deposit_amount, bills_included, lease_status "
			"FROM lease_agreement WHERE 1=1 "
		)
		params: dict[str, object] = {}
		if tenant_id is not None:
			query += "AND tenant_id = :tenant_id "
			params["tenant_id"] = tenant_id
		if apartment_id is not None:
			query += "AND apartment_id = :apartment_id "
			params["apartment_id"] = apartment_id
		if lease_status:
			query += "AND lease_status = :lease_status "
			params["lease_status"] = lease_status
		query += "ORDER BY id DESC"

		rows = self._session.execute(text(query), params).all()
		return [
			LeaseRecord(
				id=int(row.id),
				tenant_id=int(row.tenant_id),
				apartment_id=int(row.apartment_id),
				start_date=row.start_date,
				end_date=row.end_date,
				available_from=row.available_from,
				monthly_rent=float(row.monthly_rent),
				deposit_amount=float(row.deposit_amount),
				bills_included=bool(row.bills_included),
				lease_status=str(row.lease_status),
			)
			for row in rows
		]

	def add_lease_tenant(
		self,
		lease_id: int,
		tenant_id: int,
		is_lead_tenant: bool = False,
		rent_share: float | None = None,
	) -> int:
		self._session.execute(
			text(
				"INSERT INTO lease_tenant (lease_id, tenant_id, is_lead_tenant, rent_share) "
				"VALUES (:lease_id, :tenant_id, :is_lead_tenant, :rent_share)"
			),
			{
				"lease_id": lease_id,
				"tenant_id": tenant_id,
				"is_lead_tenant": bool(is_lead_tenant),
				"rent_share": rent_share,
			},
		)
		return int(self._session.execute(text("SELECT LAST_INSERT_ID() AS id")).scalar_one())

	def list_lease_tenants(self, lease_id: int) -> list[LeaseTenantRecord]:
		rows = self._session.execute(
			text(
				"SELECT id, lease_id, tenant_id, is_lead_tenant, rent_share "
				"FROM lease_tenant "
				"WHERE lease_id = :lease_id "
				"ORDER BY is_lead_tenant DESC, id ASC"
			),
			{"lease_id": lease_id},
		).all()
		return [
			LeaseTenantRecord(
				id=int(row.id),
				lease_id=int(row.lease_id),
				tenant_id=int(row.tenant_id),
				is_lead_tenant=bool(row.is_lead_tenant),
				rent_share=float(row.rent_share) if row.rent_share is not None else None,
			)
			for row in rows
		]

	def lease_has_tenant(self, lease_id: int, tenant_id: int) -> bool:
		row = self._session.execute(
			text(
				"SELECT 1 FROM lease_tenant "
				"WHERE lease_id = :lease_id AND tenant_id = :tenant_id "
				"LIMIT 1"
			),
			{"lease_id": lease_id, "tenant_id": tenant_id},
		).first()
		return row is not None

	def get_lease_tenant_count(self, lease_id: int) -> int:
		row = self._session.execute(
			text("SELECT COUNT(*) AS total FROM lease_tenant WHERE lease_id = :lease_id"),
			{"lease_id": lease_id},
		).first()
		if row is None or row.total is None:
			return 0
		return int(row.total)

	def clear_lead_tenant(self, lease_id: int) -> None:
		self._session.execute(
			text("UPDATE lease_tenant SET is_lead_tenant = FALSE WHERE lease_id = :lease_id"),
			{"lease_id": lease_id},
		)

	def set_lead_tenant(self, lease_id: int, tenant_id: int) -> None:
		self.clear_lead_tenant(lease_id)
		self._session.execute(
			text(
				"UPDATE lease_tenant "
				"SET is_lead_tenant = TRUE "
				"WHERE lease_id = :lease_id AND tenant_id = :tenant_id"
			),
			{"lease_id": lease_id, "tenant_id": tenant_id},
		)

	def update_tenant_rent_share(self, lease_id: int, tenant_id: int, rent_share: float | None) -> None:
		self._session.execute(
			text(
				"UPDATE lease_tenant "
				"SET rent_share = :rent_share "
				"WHERE lease_id = :lease_id AND tenant_id = :tenant_id"
			),
			{"lease_id": lease_id, "tenant_id": tenant_id, "rent_share": rent_share},
		)

	def remove_lease_tenant(self, lease_id: int, tenant_id: int) -> None:
		self._session.execute(
			text(
				"DELETE FROM lease_tenant "
				"WHERE lease_id = :lease_id AND tenant_id = :tenant_id"
			),
			{"lease_id": lease_id, "tenant_id": tenant_id},
		)

	def create_change_request(
		self,
		lease_id: int,
		tenant_id: int,
		request_type: str,
		request_status: str = "REQUESTED",
		proposed_move_out_date: date | None = None,
		notes: str | None = None,
	) -> int:
		self._session.execute(
			text(
				"INSERT INTO lease_change_request "
				"(lease_id, tenant_id, request_type, request_status, proposed_move_out_date, notes) "
				"VALUES (:lease_id, :tenant_id, :request_type, :request_status, :proposed_move_out_date, :notes)"
			),
			{
				"lease_id": lease_id,
				"tenant_id": tenant_id,
				"request_type": request_type,
				"request_status": request_status,
				"proposed_move_out_date": proposed_move_out_date,
				"notes": notes,
			},
		)
		return int(self._session.execute(text("SELECT LAST_INSERT_ID() AS id")).scalar_one())

	def list_change_requests(
		self,
		lease_id: int,
		request_type: str | None = None,
		request_status: str | None = None,
	) -> list[LeaseChangeRequestRecord]:
		query = (
			"SELECT id, lease_id, tenant_id, request_type, request_status, proposed_move_out_date, "
			"approved_by_employee_id, notes "
			"FROM lease_change_request "
			"WHERE lease_id = :lease_id "
		)
		params: dict[str, object] = {"lease_id": lease_id}
		if request_type is not None:
			query += "AND request_type = :request_type "
			params["request_type"] = request_type
		if request_status is not None:
			query += "AND request_status = :request_status "
			params["request_status"] = request_status
		query += "ORDER BY id ASC"

		rows = self._session.execute(text(query), params).all()
		return [
			LeaseChangeRequestRecord(
				id=int(row.id),
				lease_id=int(row.lease_id),
				tenant_id=int(row.tenant_id),
				request_type=str(row.request_type),
				request_status=str(row.request_status),
				proposed_move_out_date=row.proposed_move_out_date,
				approved_by_employee_id=(
					int(row.approved_by_employee_id)
					if row.approved_by_employee_id is not None
					else None
				),
				notes=str(row.notes) if row.notes is not None else None,
			)
			for row in rows
		]

	def update_change_request_status(
		self,
		request_id: int,
		request_status: str,
		approved_by_employee_id: int | None = None,
		notes: str | None = None,
	) -> None:
		self._session.execute(
			text(
				"UPDATE lease_change_request "
				"SET request_status = :request_status, "
				"approved_by_employee_id = :approved_by_employee_id, "
				"notes = COALESCE(:notes, notes) "
				"WHERE id = :request_id"
			),
			{
				"request_id": request_id,
				"request_status": request_status,
				"approved_by_employee_id": approved_by_employee_id,
				"notes": notes,
			},
		)
