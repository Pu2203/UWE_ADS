"""Complaint submission form dialog.
Author: Aceline - 24019399
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime

from sqlalchemy import text
from sqlalchemy.orm import Session


@dataclass
class TenantRecord:
    id: int
    first_name: str
    last_name: str
    email: str
    phone: str | None
    occupation: str | None
    status: str
    dob: date | None
    created_by_employee_id: int
    created_at: datetime | None = None
    created_by_label: str | None = None
    lease_count: int = 0
    active_lease_count: int = 0
    complaint_count: int = 0
    payment_count: int = 0


class TenantRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def get_employee_id_by_account(
        self,
        account_id: int,
        office_id: int | None = None,
    ) -> int | None:
        query = (
            "SELECT e.id AS employee_id "
            "FROM employee_account ea "
            "JOIN employee e ON e.id = ea.employee_id "
            "WHERE ea.account_id = :account_id "
        )
        params: dict[str, object] = {"account_id": account_id}
        if office_id is not None:
            query += "AND e.office_id = :office_id "
            params["office_id"] = office_id
        query += "LIMIT 1"

        row = self._session.execute(text(query), params).first()
        if row is None:
            return None
        return int(row.employee_id)

    def create_tenant(
        self,
        created_by_employee_id: int,
        status: str = "ACTIVE",
    ) -> int:
        self._session.execute(
            text(
                "INSERT INTO tenant (created_by_employee_id, status) "
                "VALUES (:created_by_employee_id, :status)"
            ),
            {
                "created_by_employee_id": created_by_employee_id,
                "status": status,
            },
        )
        return int(
            self._session.execute(text("SELECT LAST_INSERT_ID() AS id")).scalar_one()
        )

    def create_profile(
        self,
        tenant_id: int,
        first_name: str,
        last_name: str,
        email: str,
        phone: str,
        ni_cipher: bytes,
        ni_hash: bytes,
        dob: date | None = None,
        occupation: str | None = None,
    ) -> None:
        self._session.execute(
            text(
                "INSERT INTO tenant_profile ("
                "tenant_id, first_name, last_name, email, phone, ni_cipher, ni_hash, dob, occupation"
                ") VALUES ("
                ":tenant_id, :first_name, :last_name, :email, :phone, :ni_cipher, :ni_hash, :dob, :occupation"
                ")"
            ),
            {
                "tenant_id": tenant_id,
                "first_name": first_name,
                "last_name": last_name,
                "email": email,
                "phone": phone,
                "ni_cipher": ni_cipher,
                "ni_hash": ni_hash,
                "dob": dob,
                "occupation": occupation,
            },
        )

    def update_profile(
        self,
        tenant_id: int,
        first_name: str,
        last_name: str,
        email: str,
        phone: str,
        dob: date | None = None,
        occupation: str | None = None,
        ni_cipher: bytes | None = None,
        ni_hash: bytes | None = None,
    ) -> None:
        query = (
            "UPDATE tenant_profile "
            "SET first_name = :first_name, "
            "last_name = :last_name, "
            "email = :email, "
            "phone = :phone, "
            "dob = :dob, "
            "occupation = :occupation "
        )
        params: dict[str, object] = {
            "tenant_id": tenant_id,
            "first_name": first_name,
            "last_name": last_name,
            "email": email,
            "phone": phone,
            "dob": dob,
            "occupation": occupation,
        }
        if ni_cipher is not None and ni_hash is not None:
            query += ", ni_cipher = :ni_cipher, ni_hash = :ni_hash "
            params["ni_cipher"] = ni_cipher
            params["ni_hash"] = ni_hash
        query += "WHERE tenant_id = :tenant_id"
        self._session.execute(text(query), params)

    def update_status(self, tenant_id: int, status: str) -> None:
        self._session.execute(
            text("UPDATE tenant SET status = :status WHERE id = :tenant_id"),
            {"tenant_id": tenant_id, "status": status},
        )

    def email_exists(
        self,
        email: str,
        exclude_tenant_id: int | None = None,
    ) -> bool:
        query = (
            "SELECT 1 "
            "FROM tenant_profile tp "
            "WHERE LOWER(tp.email) = :email "
        )
        params: dict[str, object] = {"email": email.strip().lower()}
        if exclude_tenant_id is not None:
            query += "AND tp.tenant_id <> :exclude_tenant_id "
            params["exclude_tenant_id"] = exclude_tenant_id
        query += "LIMIT 1"
        row = self._session.execute(text(query), params).first()
        return row is not None

    def ni_hash_exists(
        self,
        ni_hash: bytes,
        exclude_tenant_id: int | None = None,
    ) -> bool:
        query = (
            "SELECT 1 "
            "FROM tenant_profile tp "
            "WHERE tp.ni_hash = :ni_hash "
        )
        params: dict[str, object] = {"ni_hash": ni_hash}
        if exclude_tenant_id is not None:
            query += "AND tp.tenant_id <> :exclude_tenant_id "
            params["exclude_tenant_id"] = exclude_tenant_id
        query += "LIMIT 1"
        row = self._session.execute(text(query), params).first()
        return row is not None

    def get_by_id(
        self,
        tenant_id: int,
        office_id: int | None = None,
    ) -> TenantRecord | None:
        query = (
            "SELECT t.id, t.created_by_employee_id, t.status, t.created_at, "
            "tp.first_name, tp.last_name, tp.email, tp.phone, tp.dob, tp.occupation, "
            "CONCAT(creator.first_name, ' ', creator.last_name, ' (#', creator.id, ')') AS created_by_label, "
            "COALESCE(lease_stats.lease_count, 0) AS lease_count, "
            "COALESCE(lease_stats.active_lease_count, 0) AS active_lease_count, "
            "COALESCE(complaint_stats.complaint_count, 0) AS complaint_count, "
            "COALESCE(payment_stats.payment_count, 0) AS payment_count "
            "FROM tenant t "
            "JOIN tenant_profile tp ON tp.tenant_id = t.id "
            "JOIN employee creator ON creator.id = t.created_by_employee_id "
            "LEFT JOIN ("
            "    SELECT tenant_id, "
            "           COUNT(*) AS lease_count, "
            "           SUM(CASE WHEN lease_status = 'ACTIVE' THEN 1 ELSE 0 END) AS active_lease_count "
            "    FROM ("
            "        SELECT la.id, la.tenant_id, la.lease_status "
            "        FROM lease_agreement la "
            "        UNION "
            "        SELECT la.id, lt.tenant_id, la.lease_status "
            "        FROM lease_agreement la "
            "        JOIN lease_tenant lt ON lt.lease_id = la.id"
            "    ) lease_union "
            "    GROUP BY tenant_id"
            ") lease_stats ON lease_stats.tenant_id = t.id "
            "LEFT JOIN ("
            "    SELECT c.tenant_id, COUNT(*) AS complaint_count "
            "    FROM complaint c "
            "    GROUP BY c.tenant_id"
            ") complaint_stats ON complaint_stats.tenant_id = t.id "
            "LEFT JOIN ("
            "    SELECT la.tenant_id, COUNT(p.id) AS payment_count "
            "    FROM lease_agreement la "
            "    JOIN invoice i ON i.lease_id = la.id "
            "    JOIN payment p ON p.invoice_id = i.id "
            "    GROUP BY la.tenant_id"
            ") payment_stats ON payment_stats.tenant_id = t.id "
            "WHERE t.id = :tenant_id "
        )
        params: dict[str, object] = {"tenant_id": tenant_id}
        if office_id is not None:
            query += "AND creator.office_id = :office_id "
            params["office_id"] = office_id
        query += "LIMIT 1"

        row = self._session.execute(text(query), params).first()
        if row is None:
            return None
        return self._to_record(row)

    def list(
        self,
        search: str | None = None,
        status: str | None = None,
        office_id: int | None = None,
    ) -> list[TenantRecord]:
        query = (
            "SELECT t.id, t.created_by_employee_id, t.status, t.created_at, "
            "tp.first_name, tp.last_name, tp.email, tp.phone, tp.dob, tp.occupation, "
            "CONCAT(creator.first_name, ' ', creator.last_name, ' (#', creator.id, ')') AS created_by_label, "
            "COALESCE(lease_stats.lease_count, 0) AS lease_count, "
            "COALESCE(lease_stats.active_lease_count, 0) AS active_lease_count, "
            "COALESCE(complaint_stats.complaint_count, 0) AS complaint_count, "
            "COALESCE(payment_stats.payment_count, 0) AS payment_count "
            "FROM tenant t "
            "JOIN tenant_profile tp ON tp.tenant_id = t.id "
            "JOIN employee creator ON creator.id = t.created_by_employee_id "
            "LEFT JOIN ("
            "    SELECT tenant_id, "
            "           COUNT(*) AS lease_count, "
            "           SUM(CASE WHEN lease_status = 'ACTIVE' THEN 1 ELSE 0 END) AS active_lease_count "
            "    FROM ("
            "        SELECT la.id, la.tenant_id, la.lease_status "
            "        FROM lease_agreement la "
            "        UNION "
            "        SELECT la.id, lt.tenant_id, la.lease_status "
            "        FROM lease_agreement la "
            "        JOIN lease_tenant lt ON lt.lease_id = la.id"
            "    ) lease_union "
            "    GROUP BY tenant_id"
            ") lease_stats ON lease_stats.tenant_id = t.id "
            "LEFT JOIN ("
            "    SELECT c.tenant_id, COUNT(*) AS complaint_count "
            "    FROM complaint c "
            "    GROUP BY c.tenant_id"
            ") complaint_stats ON complaint_stats.tenant_id = t.id "
            "LEFT JOIN ("
            "    SELECT la.tenant_id, COUNT(p.id) AS payment_count "
            "    FROM lease_agreement la "
            "    JOIN invoice i ON i.lease_id = la.id "
            "    JOIN payment p ON p.invoice_id = i.id "
            "    GROUP BY la.tenant_id"
            ") payment_stats ON payment_stats.tenant_id = t.id "
            "WHERE 1 = 1 "
        )
        params: dict[str, object] = {}
        if search:
            query += (
                "AND ("
                "LOWER(CONCAT(tp.first_name, ' ', tp.last_name)) LIKE :search "
                "OR LOWER(tp.email) LIKE :search "
                "OR LOWER(COALESCE(tp.phone, '')) LIKE :search"
                ") "
            )
            params["search"] = f"%{search.strip().lower()}%"
        if status:
            query += "AND t.status = :status "
            params["status"] = status
        if office_id is not None:
            query += "AND creator.office_id = :office_id "
            params["office_id"] = office_id
        query += "ORDER BY tp.first_name, tp.last_name, t.id"

        rows = self._session.execute(text(query), params).all()
        return [self._to_record(row) for row in rows]

    @staticmethod
    def _to_record(row: object) -> TenantRecord:
        return TenantRecord(
            id=int(row.id),
            first_name=str(row.first_name),
            last_name=str(row.last_name),
            email=str(row.email),
            phone=str(row.phone).strip() if row.phone is not None else None,
            occupation=str(row.occupation).strip() if row.occupation is not None else None,
            status=str(row.status),
            dob=row.dob,
            created_by_employee_id=int(row.created_by_employee_id),
            created_at=row.created_at,
            created_by_label=(
                str(row.created_by_label).strip()
                if row.created_by_label is not None
                else None
            ),
            lease_count=int(row.lease_count or 0),
            active_lease_count=int(row.active_lease_count or 0),
            complaint_count=int(row.complaint_count or 0),
            payment_count=int(row.payment_count or 0),
        )
