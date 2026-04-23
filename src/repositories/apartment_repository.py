"""Author: Quang - 25037726"""

from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy import text
from sqlalchemy.orm import Session


@dataclass
class ApartmentRecord:
    id: int
    building_id: int
    apartment_type_id: int
    apartment_number: str
    floor: int | None
    bedrooms: int
    bathrooms: int
    furnishing_type: str | None
    parking_type: str | None
    council_tax_band: str | None
    square_feet: float | None
    max_tenants: int
    active_tenants: int
    is_student_only: bool
    monthly_rent: float
    occupancy_status: str
    description: str | None
    building_name: str
    line1: str
    city: str
    apartment_type_code: str


class ApartmentRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def _table_exists(self, table_name: str) -> bool:
        row = self._session.execute(
            text(
                "SELECT COUNT(*) AS total "
                "FROM information_schema.tables "
                "WHERE table_schema = DATABASE() AND table_name = :table_name"
            ),
            {"table_name": table_name},
        ).first()
        if row is None:
            return False
        return bool(int(row.total or 0))

    def list_apartment_types(self) -> list[tuple[int, str]]:
        rows = self._session.execute(
            text("SELECT id, code FROM apartment_type ORDER BY code")
        ).all()
        return [(int(r.id), str(r.code)) for r in rows]

    def create_apartment_type(self, code: str, description: str | None = None) -> int:
        self._session.execute(
            text(
                "INSERT INTO apartment_type (code, description) VALUES (:code, :description)"
            ),
            {
                "code": code,
                "description": description or code.replace("_", " ").title(),
            },
        )
        return int(self._session.execute(text("SELECT LAST_INSERT_ID() AS id")).scalar_one())

    def get_apartment_type_id(self, code: str) -> int | None:
        row = self._session.execute(
            text("SELECT id FROM apartment_type WHERE code = :code"),
            {"code": code},
        ).first()
        if row is None:
            return None
        return int(row.id)

    def list_cities(self) -> list[tuple[int, str]]:
        rows = self._session.execute(
            text(
                "SELECT MIN(a.id) AS id, a.city "
                "FROM address a "
                "GROUP BY a.city "
                "ORDER BY a.city"
            )
        ).all()
        return [(int(r.id), str(r.city)) for r in rows]

    def city_exists(self, city: str) -> bool:
        row = self._session.execute(
            text("SELECT 1 FROM address WHERE LOWER(city) = LOWER(:city) LIMIT 1"),
            {"city": city},
        ).first()
        return row is not None

    def create_city(self, city: str) -> int:
        # Insert a seed address so city appears in global city options.
        self._session.execute(
            text(
                "INSERT INTO address (line1, line2, city, postcode, country) "
                "VALUES (:line1, NULL, :city, :postcode, :country)"
            ),
            {
                "line1": f"{city} Central",
                "city": city,
                "postcode": "N/A",
                "country": "United Kingdom",
            },
        )
        return int(self._session.execute(text("SELECT LAST_INSERT_ID() AS id")).scalar_one())

    def get_city_name_by_address_id(self, address_id: int) -> str | None:
        row = self._session.execute(
            text("SELECT city FROM address WHERE id = :id"),
            {"id": address_id},
        ).first()
        if row is None:
            return None
        return str(row.city)

    def get_default_office_id(self) -> int | None:
        row = self._session.execute(text("SELECT id FROM office ORDER BY id LIMIT 1")).first()
        if row is None:
            return None
        return int(row.id)

    def get_office_id_by_city(self, city: str) -> int | None:
        row = self._session.execute(
            text(
                "SELECT o.id "
                "FROM office o "
                "JOIN address a ON a.id = o.address_id "
                "WHERE LOWER(a.city) = LOWER(:city) "
                "ORDER BY o.id "
                "LIMIT 1"
            ),
            {"city": city},
        ).first()
        if row is None:
            return None
        return int(row.id)

    def get_office_address_and_city(self, office_id: int) -> tuple[int, str] | None:
        row = self._session.execute(
            text(
                "SELECT a.id AS address_id, a.city "
                "FROM office o "
                "JOIN address a ON a.id = o.address_id "
                "WHERE o.id = :office_id "
                "LIMIT 1"
            ),
            {"office_id": office_id},
        ).first()
        if row is None:
            return None
        return int(row.address_id), str(row.city)

    def get_office_id_for_apartment(self, apartment_id: int) -> int | None:
        row = self._session.execute(
            text(
                "SELECT b.office_id "
                "FROM apartment ap "
                "JOIN building b ON b.id = ap.building_id "
                "WHERE ap.id = :apartment_id "
                "LIMIT 1"
            ),
            {"apartment_id": apartment_id},
        ).first()
        if row is None:
            return None
        return int(row.office_id)

    def get_or_create_address(self, line1: str, city: str) -> int:
        existing = self._session.execute(
            text("SELECT id FROM address WHERE line1 = :line1 AND city = :city ORDER BY id LIMIT 1"),
            {"line1": line1, "city": city},
        ).first()
        if existing is not None:
            return int(existing.id)
        self._session.execute(
            text(
                "INSERT INTO address (line1, line2, city, postcode, country) "
                "VALUES (:line1, NULL, :city, :postcode, 'United Kingdom')"
            ),
            {"line1": line1, "city": city, "postcode": "N/A"},
        )
        return int(self._session.execute(text("SELECT LAST_INSERT_ID() AS id")).scalar_one())

    def get_or_create_building(self, office_id: int, address_id: int, building_name: str) -> int:
        existing = self._session.execute(
            text(
                "SELECT id FROM building "
                "WHERE office_id = :office_id AND address_id = :address_id AND building_name = :building_name "
                "ORDER BY id LIMIT 1"
            ),
            {"office_id": office_id, "address_id": address_id, "building_name": building_name},
        ).first()
        if existing is not None:
            return int(existing.id)
        self._session.execute(
            text(
                "INSERT INTO building (office_id, address_id, building_name) "
                "VALUES (:office_id, :address_id, :building_name)"
            ),
            {"office_id": office_id, "address_id": address_id, "building_name": building_name},
        )
        return int(self._session.execute(text("SELECT LAST_INSERT_ID() AS id")).scalar_one())

    def generate_apartment_number(self, building_id: int) -> str:
        row = self._session.execute(
            text("SELECT COUNT(*) AS total FROM apartment WHERE building_id = :building_id"),
            {"building_id": building_id},
        ).first()
        next_index = int(row.total or 0) + 1 if row is not None else 1
        while True:
            candidate = f"AUTO-{next_index:03d}"
            exists = self._session.execute(
                text(
                    "SELECT 1 FROM apartment "
                    "WHERE building_id = :building_id AND apartment_number = :apartment_number "
                    "LIMIT 1"
                ),
                {"building_id": building_id, "apartment_number": candidate},
            ).first()
            if exists is None:
                return candidate
            next_index += 1

    def apartment_number_exists_in_building(
        self,
        building_id: int,
        apartment_number: str,
        exclude_apartment_id: int | None = None,
    ) -> bool:
        query = (
            "SELECT 1 FROM apartment "
            "WHERE building_id = :building_id AND apartment_number = :apartment_number "
        )
        params: dict[str, object] = {
            "building_id": building_id,
            "apartment_number": apartment_number,
        }
        if exclude_apartment_id is not None:
            query += "AND id <> :exclude_apartment_id "
            params["exclude_apartment_id"] = exclude_apartment_id
        query += "LIMIT 1"
        row = self._session.execute(text(query), params).first()
        return row is not None

    def filter(
        self,
        city: str | None = None,
        apartment_type_code: str | None = None,
        status: str | None = None,
        search: str | None = None,
        office_id: int | None = None,
    ) -> list[ApartmentRecord]:
        query = (
            "SELECT ap.id, ap.building_id, ap.apartment_type_id, ap.apartment_number, ap.floor, "
            "ap.bedrooms, ap.bathrooms, ap.furnishing_type, ap.parking_type, ap.council_tax_band, "
            "ap.square_feet, ap.max_tenants, "
            "COALESCE(lt.tenant_count, 0) + COALESCE(ll.legacy_count, 0) AS active_tenants, "
            "ap.is_student_only, ap.monthly_rent, ap.occupancy_status, ap.description, "
            "b.building_name, a.line1, a.city, at.code AS apartment_type_code "
            "FROM apartment ap "
            "JOIN building b ON b.id = ap.building_id "
            "JOIN address a ON a.id = b.address_id "
            "JOIN apartment_type at ON at.id = ap.apartment_type_id "
            "LEFT JOIN ("
            "SELECT la.apartment_id, COUNT(ltx.id) AS tenant_count "
            "FROM lease_agreement la "
            "JOIN lease_tenant ltx ON ltx.lease_id = la.id "
            "WHERE la.lease_status IN ('ACTIVE', 'PENDING') "
            "GROUP BY la.apartment_id"
            ") lt ON lt.apartment_id = ap.id "
            "LEFT JOIN ("
            "SELECT la.apartment_id, COUNT(*) AS legacy_count "
            "FROM lease_agreement la "
            "WHERE la.lease_status IN ('ACTIVE', 'PENDING') "
            "AND NOT EXISTS (SELECT 1 FROM lease_tenant ltx2 WHERE ltx2.lease_id = la.id) "
            "GROUP BY la.apartment_id"
            ") ll ON ll.apartment_id = ap.id "
            "WHERE 1=1 "
        )
        params: dict[str, object] = {}
        if city:
            query += "AND a.city = :city "
            params["city"] = city
        if office_id is not None:
            query += "AND b.office_id = :office_id "
            params["office_id"] = office_id
        if apartment_type_code:
            query += "AND at.code = :apartment_type_code "
            params["apartment_type_code"] = apartment_type_code
        if status:
            query += "AND ap.occupancy_status = :status "
            params["status"] = status
        if search and search.strip():
            query += "AND (ap.apartment_number LIKE :search OR b.building_name LIKE :search OR a.line1 LIKE :search) "
            params["search"] = f"%{search.strip()}%"
        query += "ORDER BY ap.apartment_number"

        rows = self._session.execute(text(query), params).all()
        return [
            ApartmentRecord(
                id=int(r.id),
                building_id=int(r.building_id),
                apartment_type_id=int(r.apartment_type_id),
                apartment_number=str(r.apartment_number),
                floor=int(r.floor) if r.floor is not None else None,
                bedrooms=int(r.bedrooms),
                bathrooms=int(r.bathrooms),
                furnishing_type=str(r.furnishing_type) if r.furnishing_type is not None else None,
                parking_type=str(r.parking_type) if r.parking_type is not None else None,
                council_tax_band=str(r.council_tax_band) if r.council_tax_band is not None else None,
                square_feet=float(r.square_feet) if r.square_feet is not None else None,
                max_tenants=int(r.max_tenants),
                active_tenants=int(r.active_tenants or 0),
                is_student_only=bool(r.is_student_only),
                monthly_rent=float(r.monthly_rent),
                occupancy_status=str(r.occupancy_status),
                description=str(r.description) if r.description is not None else None,
                building_name=str(r.building_name),
                line1=str(r.line1),
                city=str(r.city),
                apartment_type_code=str(r.apartment_type_code),
            )
            for r in rows
        ]

    def get_by_id(self, apartment_id: int) -> ApartmentRecord | None:
        rows = self._session.execute(
            text(
                "SELECT ap.id, ap.building_id, ap.apartment_type_id, ap.apartment_number, ap.floor, "
                "ap.bedrooms, ap.bathrooms, ap.furnishing_type, ap.parking_type, ap.council_tax_band, "
                "ap.square_feet, ap.max_tenants, "
                "COALESCE(lt.tenant_count, 0) + COALESCE(ll.legacy_count, 0) AS active_tenants, "
                "ap.is_student_only, ap.monthly_rent, ap.occupancy_status, ap.description, "
                "b.building_name, a.line1, a.city, at.code AS apartment_type_code "
                "FROM apartment ap "
                "JOIN building b ON b.id = ap.building_id "
                "JOIN address a ON a.id = b.address_id "
                "JOIN apartment_type at ON at.id = ap.apartment_type_id "
                "LEFT JOIN ("
                "SELECT la.apartment_id, COUNT(ltx.id) AS tenant_count "
                "FROM lease_agreement la "
                "JOIN lease_tenant ltx ON ltx.lease_id = la.id "
                "WHERE la.lease_status IN ('ACTIVE', 'PENDING') "
                "GROUP BY la.apartment_id"
                ") lt ON lt.apartment_id = ap.id "
                "LEFT JOIN ("
                "SELECT la.apartment_id, COUNT(*) AS legacy_count "
                "FROM lease_agreement la "
                "WHERE la.lease_status IN ('ACTIVE', 'PENDING') "
                "AND NOT EXISTS (SELECT 1 FROM lease_tenant ltx2 WHERE ltx2.lease_id = la.id) "
                "GROUP BY la.apartment_id"
                ") ll ON ll.apartment_id = ap.id "
                "WHERE ap.id = :id"
            ),
            {"id": apartment_id},
        ).first()
        if rows is None:
            return None
        r = rows
        return ApartmentRecord(
            id=int(r.id),
            building_id=int(r.building_id),
            apartment_type_id=int(r.apartment_type_id),
            apartment_number=str(r.apartment_number),
            floor=int(r.floor) if r.floor is not None else None,
            bedrooms=int(r.bedrooms),
            bathrooms=int(r.bathrooms),
            furnishing_type=str(r.furnishing_type) if r.furnishing_type is not None else None,
            parking_type=str(r.parking_type) if r.parking_type is not None else None,
            council_tax_band=str(r.council_tax_band) if r.council_tax_band is not None else None,
            square_feet=float(r.square_feet) if r.square_feet is not None else None,
            max_tenants=int(r.max_tenants),
            active_tenants=int(r.active_tenants or 0),
            is_student_only=bool(r.is_student_only),
            monthly_rent=float(r.monthly_rent),
            occupancy_status=str(r.occupancy_status),
            description=str(r.description) if r.description is not None else None,
            building_name=str(r.building_name),
            line1=str(r.line1),
            city=str(r.city),
            apartment_type_code=str(r.apartment_type_code),
        )

    def list_current_occupant_labels(self, apartment_id: int) -> list[str]:
        if self._table_exists("tenant_profile"):
            tenant_join = "LEFT JOIN tenant_profile tp ON tp.tenant_id = occ.tenant_id "
            label_expr = (
                "CONCAT(COALESCE(tp.first_name, 'Tenant'), ' ', "
                "COALESCE(tp.last_name, ''), ' (#', occ.tenant_id, ')')"
            )
        elif self._table_exists("tenant_info"):
            tenant_join = "LEFT JOIN tenant_info ti ON ti.tenant_id = occ.tenant_id "
            label_expr = (
                "CONCAT(COALESCE(ti.first_name, 'Tenant'), ' ', "
                "COALESCE(ti.last_name, ''), ' (#', occ.tenant_id, ')')"
            )
        else:
            tenant_join = ""
            label_expr = "CONCAT('Tenant (#', occ.tenant_id, ')')"

        rows = self._session.execute(
            text(
                "SELECT DISTINCT occ.tenant_id, "
                f"{label_expr} AS label "
                "FROM ("
                "SELECT ltx.tenant_id "
                "FROM lease_agreement la "
                "JOIN lease_tenant ltx ON ltx.lease_id = la.id "
                "WHERE la.apartment_id = :apartment_id "
                "AND la.lease_status IN ('ACTIVE', 'PENDING') "
                "UNION "
                "SELECT la.tenant_id "
                "FROM lease_agreement la "
                "WHERE la.apartment_id = :apartment_id "
                "AND la.lease_status IN ('ACTIVE', 'PENDING') "
                "AND NOT EXISTS (SELECT 1 FROM lease_tenant ltx2 WHERE ltx2.lease_id = la.id)"
                ") occ "
                f"{tenant_join}"
                "ORDER BY label"
            ),
            {"apartment_id": apartment_id},
        ).all()
        return [str(row.label).strip() for row in rows if row.label is not None]

    def get_maintenance_request_counts(self, apartment_id: int) -> tuple[int, int]:
        row = self._session.execute(
            text(
                "SELECT COUNT(*) AS total_requests, "
                "COALESCE(SUM(CASE "
                "WHEN request_status IN ('NEW', 'SCHEDULED', 'IN_PROGRESS') THEN 1 "
                "ELSE 0 END), 0) AS open_requests "
                "FROM maintenance_request "
                "WHERE apartment_id = :apartment_id"
            ),
            {"apartment_id": apartment_id},
        ).first()
        if row is None:
            return 0, 0
        return int(row.total_requests or 0), int(row.open_requests or 0)

    def create(
        self,
        building_id: int,
        apartment_type_id: int,
        apartment_number: str,
        floor: int | None,
        bedrooms: int,
        bathrooms: int,
        furnishing_type: str | None,
        parking_type: str | None,
        council_tax_band: str | None,
        square_feet: float,
        max_tenants: int,
        is_student_only: bool,
        monthly_rent: float,
        occupancy_status: str,
        description: str | None,
    ) -> int:
        self._session.execute(
            text(
                "INSERT INTO apartment "
                "(building_id, apartment_type_id, apartment_number, floor, bedrooms, bathrooms, furnishing_type, parking_type, council_tax_band, square_feet, max_tenants, is_student_only, monthly_rent, occupancy_status, description) "
                "VALUES (:building_id, :apartment_type_id, :apartment_number, :floor, :bedrooms, :bathrooms, :furnishing_type, :parking_type, :council_tax_band, :square_feet, :max_tenants, :is_student_only, :monthly_rent, :occupancy_status, :description)"
            ),
            {
                "building_id": building_id,
                "apartment_type_id": apartment_type_id,
                "apartment_number": apartment_number,
                "floor": floor,
                "bedrooms": bedrooms,
                "bathrooms": bathrooms,
                "furnishing_type": furnishing_type,
                "parking_type": parking_type,
                "council_tax_band": council_tax_band,
                "square_feet": square_feet,
                "max_tenants": max_tenants,
                "is_student_only": is_student_only,
                "monthly_rent": monthly_rent,
                "occupancy_status": occupancy_status,
                "description": description,
            },
        )
        new_id = self._session.execute(text("SELECT LAST_INSERT_ID() AS id")).scalar_one()
        return int(new_id)

    def update(
        self,
        apartment_id: int,
        building_id: int,
        apartment_type_id: int,
        apartment_number: str,
        floor: int | None,
        bedrooms: int,
        bathrooms: int,
        furnishing_type: str | None,
        parking_type: str | None,
        council_tax_band: str | None,
        square_feet: float,
        max_tenants: int,
        is_student_only: bool,
        monthly_rent: float,
        occupancy_status: str,
        description: str | None,
    ) -> None:
        self._session.execute(
            text(
                "UPDATE apartment "
                "SET building_id = :building_id, apartment_type_id = :apartment_type_id, apartment_number = :apartment_number, floor = :floor, "
                "bedrooms = :bedrooms, bathrooms = :bathrooms, furnishing_type = :furnishing_type, parking_type = :parking_type, council_tax_band = :council_tax_band, "
                "square_feet = :square_feet, max_tenants = :max_tenants, is_student_only = :is_student_only, monthly_rent = :monthly_rent, occupancy_status = :occupancy_status, description = :description "
                "WHERE id = :id"
            ),
            {
                "id": apartment_id,
                "building_id": building_id,
                "apartment_type_id": apartment_type_id,
                "apartment_number": apartment_number,
                "floor": floor,
                "bedrooms": bedrooms,
                "bathrooms": bathrooms,
                "furnishing_type": furnishing_type,
                "parking_type": parking_type,
                "council_tax_band": council_tax_band,
                "square_feet": square_feet,
                "max_tenants": max_tenants,
                "is_student_only": is_student_only,
                "monthly_rent": monthly_rent,
                "occupancy_status": occupancy_status,
                "description": description,
            },
        )

    def delete(self, apartment_id: int) -> None:
        self._session.execute(
            text("DELETE FROM apartment WHERE id = :id"),
            {"id": apartment_id},
        )
