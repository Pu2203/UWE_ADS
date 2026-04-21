# Author: Suyog Thapa - 24004906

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
	minimum_tenancy_months: int
	bills_included: bool
	lease_status: str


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

	def update_apartment_status(self, apartment_id: int, status: str) -> None:
		self._session.execute(
			text("UPDATE apartment SET occupancy_status = :status WHERE id = :id"),
			{"id": apartment_id, "status": status},
		)

	def create(
		self,
		tenant_id: int,
		apartment_id: int,
		start_date: date,
		end_date: date,
		monthly_rent: float,
		deposit_amount: float,
		minimum_tenancy_months: int,
		bills_included: bool,
		lease_status: str,
		available_from: date | None = None,
	) -> int:
		self._session.execute(
			text(
				"INSERT INTO lease_agreement "
				"(tenant_id, apartment_id, start_date, end_date, available_from, monthly_rent, deposit_amount, minimum_tenancy_months, bills_included, lease_status) "
				"VALUES (:tenant_id, :apartment_id, :start_date, :end_date, :available_from, :monthly_rent, :deposit_amount, :minimum_tenancy_months, :bills_included, :lease_status)"
			),
			{
				"tenant_id": tenant_id,
				"apartment_id": apartment_id,
				"start_date": start_date,
				"end_date": end_date,
				"available_from": available_from,
				"monthly_rent": monthly_rent,
				"deposit_amount": deposit_amount,
				"minimum_tenancy_months": minimum_tenancy_months,
				"bills_included": bills_included,
				"lease_status": lease_status,
			},
		)
		lease_id = self._session.execute(text("SELECT LAST_INSERT_ID() AS id")).scalar_one()
		return int(lease_id)

	def get_by_id(self, lease_id: int) -> LeaseRecord | None:
		row = self._session.execute(
			text(
				"SELECT id, tenant_id, apartment_id, start_date, end_date, available_from, monthly_rent, deposit_amount, minimum_tenancy_months, bills_included, lease_status "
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
			minimum_tenancy_months=int(row.minimum_tenancy_months),
			bills_included=bool(row.bills_included),
			lease_status=str(row.lease_status),
		)

	def update_status(self, lease_id: int, lease_status: str) -> None:
		self._session.execute(
			text("UPDATE lease_agreement SET lease_status = :status WHERE id = :id"),
			{"id": lease_id, "status": lease_status},
		)

	def get_active_lease_for_apartment(
		self,
		apartment_id: int,
		exclude_lease_id: int | None = None,
	) -> LeaseRecord | None:
		query = (
			"SELECT id, tenant_id, apartment_id, start_date, end_date, available_from, monthly_rent, deposit_amount, minimum_tenancy_months, bills_included, lease_status "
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
			minimum_tenancy_months=int(row.minimum_tenancy_months),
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
			"SELECT id, tenant_id, apartment_id, start_date, end_date, available_from, monthly_rent, deposit_amount, minimum_tenancy_months, bills_included, lease_status "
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
				minimum_tenancy_months=int(row.minimum_tenancy_months),
				bills_included=bool(row.bills_included),
				lease_status=str(row.lease_status),
			)
			for row in rows
		]
