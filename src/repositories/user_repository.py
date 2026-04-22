from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy import text
from sqlalchemy.orm import Session


@dataclass
class ManagedUserRecord:
    account_id: int
    employee_id: int
    username: str
    account_status: str
    first_name: str
    last_name: str
    email: str
    phone: str | None
    employment_status: str
    office_id: int
    office_name: str
    city_name: str | None
    role_code: str | None
    role_name: str | None


@dataclass
class OfficeOptionRecord:
    id: int
    label: str


@dataclass
class OfficeDetailRecord:
    id: int
    office_name: str
    city_name: str
    line1: str
    postcode: str
    phone: str | None
    email: str | None
    is_active: bool


@dataclass
class RoleOptionRecord:
    code: str
    name: str


class UserRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def list_users(self, office_id: int | None = None) -> list[ManagedUserRecord]:
        where_clause = "WHERE a.account_type = 'EMPLOYEE' "
        params: dict[str, object] = {}
        if office_id is not None:
            where_clause += "AND o.id = :office_id "
            params["office_id"] = office_id
        rows = self._session.execute(
            text(
                "SELECT "
                "a.id AS account_id, "
                "e.id AS employee_id, "
                "a.username, "
                "a.status AS account_status, "
                "e.first_name, "
                "e.last_name, "
                "e.email, "
                "e.phone, "
                "e.employment_status, "
                "o.id AS office_id, "
                "o.name AS office_name, "
                "adr.city AS city_name, "
                "r.code AS role_code, "
                "r.name AS role_name "
                "FROM account a "
                "JOIN employee_account ea ON ea.account_id = a.id "
                "JOIN employee e ON e.id = ea.employee_id "
                "JOIN office o ON o.id = e.office_id "
                "LEFT JOIN address adr ON adr.id = o.address_id "
                "LEFT JOIN employee_role_assignment era ON era.id = ("
                "  SELECT era2.id FROM employee_role_assignment era2 "
                "  WHERE era2.employee_id = e.id "
                "  ORDER BY era2.assigned_at DESC, era2.id DESC "
                "  LIMIT 1"
                ") "
                "LEFT JOIN role r ON r.id = era.role_id "
                f"{where_clause}"
                "ORDER BY a.username"
            ),
            params,
        ).all()
        return [self._to_record(row) for row in rows]

    def get_user(self, account_id: int, office_id: int | None = None) -> ManagedUserRecord | None:
        office_clause = ""
        params: dict[str, object] = {"account_id": account_id}
        if office_id is not None:
            office_clause = "AND o.id = :office_id "
            params["office_id"] = office_id
        row = self._session.execute(
            text(
                "SELECT "
                "a.id AS account_id, "
                "e.id AS employee_id, "
                "a.username, "
                "a.status AS account_status, "
                "e.first_name, "
                "e.last_name, "
                "e.email, "
                "e.phone, "
                "e.employment_status, "
                "o.id AS office_id, "
                "o.name AS office_name, "
                "adr.city AS city_name, "
                "r.code AS role_code, "
                "r.name AS role_name "
                "FROM account a "
                "JOIN employee_account ea ON ea.account_id = a.id "
                "JOIN employee e ON e.id = ea.employee_id "
                "JOIN office o ON o.id = e.office_id "
                "LEFT JOIN address adr ON adr.id = o.address_id "
                "LEFT JOIN employee_role_assignment era ON era.id = ("
                "  SELECT era2.id FROM employee_role_assignment era2 "
                "  WHERE era2.employee_id = e.id "
                "  ORDER BY era2.assigned_at DESC, era2.id DESC "
                "  LIMIT 1"
                ") "
                "LEFT JOIN role r ON r.id = era.role_id "
                "WHERE a.id = :account_id AND a.account_type = 'EMPLOYEE' "
                f"{office_clause}"
                "LIMIT 1"
            ),
            params,
        ).first()
        if row is None:
            return None
        return self._to_record(row)

    def list_offices(self, office_id: int | None = None) -> list[OfficeOptionRecord]:
        where_clause = ""
        params: dict[str, object] = {}
        if office_id is not None:
            where_clause = "WHERE o.id = :office_id "
            params["office_id"] = office_id
        rows = self._session.execute(
            text(
                "SELECT o.id, o.name AS office_name, adr.city AS city_name "
                "FROM office o "
                "LEFT JOIN address adr ON adr.id = o.address_id "
                f"{where_clause}"
                "ORDER BY o.name, adr.city"
            ),
            params,
        ).all()
        return [
            OfficeOptionRecord(
                id=int(row.id),
                label=f"{row.office_name} ({row.city_name})" if row.city_name else str(row.office_name),
            )
            for row in rows
        ]

    def office_exists(self, office_name: str, exclude_office_id: int | None = None) -> bool:
        where_clause = "WHERE LOWER(name) = LOWER(:office_name) "
        params: dict[str, object] = {"office_name": office_name}
        if exclude_office_id is not None:
            where_clause += "AND id <> :exclude_office_id "
            params["exclude_office_id"] = exclude_office_id
        row = self._session.execute(
            text(f"SELECT 1 FROM office {where_clause} LIMIT 1"),
            params,
        ).first()
        return row is not None

    def create_office(
        self,
        office_name: str,
        city_name: str,
        line1: str,
        postcode: str,
        phone: str | None,
        email: str | None,
    ) -> int:
        self._session.execute(
            text(
                "INSERT INTO address (line1, line2, city, postcode, country) "
                "VALUES (:line1, NULL, :city, :postcode, 'United Kingdom')"
            ),
            {"line1": line1, "city": city_name, "postcode": postcode},
        )
        address_id = int(self._session.execute(text("SELECT LAST_INSERT_ID() AS id")).scalar_one())
        self._session.execute(
            text(
                "INSERT INTO office (address_id, name, phone, email, is_active) "
                "VALUES (:address_id, :name, :phone, :email, TRUE)"
            ),
            {
                "address_id": address_id,
                "name": office_name,
                "phone": phone,
                "email": email,
            },
        )
        return int(self._session.execute(text("SELECT LAST_INSERT_ID() AS id")).scalar_one())

    def list_office_details(self) -> list[OfficeDetailRecord]:
        rows = self._session.execute(
            text(
                "SELECT "
                "o.id, "
                "o.name AS office_name, "
                "adr.city AS city_name, "
                "adr.line1, "
                "adr.postcode, "
                "o.phone, "
                "o.email, "
                "o.is_active "
                "FROM office o "
                "LEFT JOIN address adr ON adr.id = o.address_id "
                "ORDER BY o.name, adr.city"
            )
        ).all()
        return [
            OfficeDetailRecord(
                id=int(row.id),
                office_name=str(row.office_name),
                city_name=str(row.city_name or ""),
                line1=str(row.line1 or ""),
                postcode=str(row.postcode or ""),
                phone=str(row.phone) if row.phone is not None else None,
                email=str(row.email) if row.email is not None else None,
                is_active=bool(row.is_active),
            )
            for row in rows
        ]

    def update_office_details(
        self,
        office_id: int,
        office_name: str,
        city_name: str,
        line1: str,
        postcode: str,
        phone: str | None,
        email: str | None,
        is_active: bool,
    ) -> bool:
        office_result = self._session.execute(
            text(
                "UPDATE office "
                "SET name = :office_name, phone = :phone, email = :email, is_active = :is_active "
                "WHERE id = :office_id"
            ),
            {
                "office_id": office_id,
                "office_name": office_name,
                "phone": phone,
                "email": email,
                "is_active": is_active,
            },
        )
        if not office_result.rowcount:
            return False

        self._session.execute(
            text(
                "UPDATE address adr "
                "JOIN office o ON o.address_id = adr.id "
                "SET adr.line1 = :line1, adr.city = :city_name, adr.postcode = :postcode "
                "WHERE o.id = :office_id"
            ),
            {
                "office_id": office_id,
                "line1": line1,
                "city_name": city_name,
                "postcode": postcode,
            },
        )
        return True

    def list_roles(self) -> list[RoleOptionRecord]:
        rows = self._session.execute(
            text(
                "SELECT code, name "
                "FROM role "
                "ORDER BY name"
            )
        ).all()
        return [RoleOptionRecord(code=str(row.code), name=str(row.name)) for row in rows]

    def update_user_profile(
        self,
        account_id: int,
        first_name: str,
        last_name: str,
        email: str,
        phone: str | None,
        employment_status: str,
        office_id: int,
    ) -> bool:
        result = self._session.execute(
            text(
                "UPDATE employee e "
                "JOIN employee_account ea ON ea.employee_id = e.id "
                "SET "
                "e.first_name = :first_name, "
                "e.last_name = :last_name, "
                "e.email = :email, "
                "e.phone = :phone, "
                "e.employment_status = :employment_status, "
                "e.office_id = :office_id "
                "WHERE ea.account_id = :account_id"
            ),
            {
                "account_id": account_id,
                "first_name": first_name,
                "last_name": last_name,
                "email": email,
                "phone": phone,
                "employment_status": employment_status,
                "office_id": office_id,
            },
        )
        return bool(result.rowcount)

    def get_account_status(self, account_id: int) -> str | None:
        row = self._session.execute(
            text("SELECT status FROM account WHERE id = :account_id LIMIT 1"),
            {"account_id": account_id},
        ).first()
        if row is None:
            return None
        return str(row.status)

    def update_account_status(self, account_id: int, status: str) -> bool:
        result = self._session.execute(
            text(
                "UPDATE account "
                "SET status = :status "
                "WHERE id = :account_id AND account_type = 'EMPLOYEE'"
            ),
            {"account_id": account_id, "status": status},
        )
        return bool(result.rowcount)

    def get_role_id(self, role_code: str) -> int | None:
        row = self._session.execute(
            text("SELECT id FROM role WHERE code = :role_code LIMIT 1"),
            {"role_code": role_code},
        ).first()
        if row is None:
            return None
        return int(row.id)

    def get_employee_id_and_office(self, account_id: int) -> tuple[int, int] | None:
        row = self._session.execute(
            text(
                "SELECT e.id AS employee_id, e.office_id "
                "FROM employee e "
                "JOIN employee_account ea ON ea.employee_id = e.id "
                "WHERE ea.account_id = :account_id "
                "LIMIT 1"
            ),
            {"account_id": account_id},
        ).first()
        if row is None:
            return None
        return int(row.employee_id), int(row.office_id)

    def assign_role(self, employee_id: int, role_id: int, office_id: int) -> None:
        # Keep role assignment single-valued for each employee.
        self._session.execute(
            text(
                "DELETE FROM employee_role_assignment "
                "WHERE employee_id = :employee_id"
            ),
            {"employee_id": employee_id},
        )

        self._session.execute(
            text(
                "INSERT INTO employee_role_assignment (employee_id, role_id, office_id) "
                "VALUES (:employee_id, :role_id, :office_id)"
            ),
            {"employee_id": employee_id, "role_id": role_id, "office_id": office_id},
        )

    @staticmethod
    def _to_record(row: object) -> ManagedUserRecord:
        return ManagedUserRecord(
            account_id=int(row.account_id),
            employee_id=int(row.employee_id),
            username=str(row.username),
            account_status=str(row.account_status),
            first_name=str(row.first_name),
            last_name=str(row.last_name),
            email=str(row.email),
            phone=str(row.phone) if row.phone is not None else None,
            employment_status=str(row.employment_status),
            office_id=int(row.office_id),
            office_name=str(row.office_name),
            city_name=str(row.city_name) if row.city_name is not None else None,
            role_code=str(row.role_code) if row.role_code is not None else None,
            role_name=str(row.role_name) if row.role_name is not None else None,
        )
