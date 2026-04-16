from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy import text
from sqlalchemy.orm import Session


@dataclass
class ApartmentRecord:
    id: int
    building_id: int
    unit_type_id: int
    unit_number: str
    floor: int | None
    rooms: int
    square_feet: float | None
    monthly_rent: float
    status: str
    building_name: str
    line1: str
    city: str
    unit_type_code: str


class ApartmentRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def list_unit_types(self) -> list[tuple[int, str]]:
        rows = self._session.execute(
            text("SELECT id, code FROM unit_type ORDER BY code")
        ).all()
        return [(int(r.id), str(r.code)) for r in rows]

    def get_unit_type_id(self, code: str) -> int | None:
        row = self._session.execute(
            text("SELECT id FROM unit_type WHERE code = :code"),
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
                "JOIN building b ON b.address_id = a.id "
                "GROUP BY a.city "
                "ORDER BY a.city"
            )
        ).all()
        return [(int(r.id), str(r.city)) for r in rows]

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

    def get_or_create_address(self, line1: str, city: str) -> int:
        existing = self._session.execute(
            text("SELECT id FROM address WHERE line1 = :line1 AND city = :city ORDER BY id LIMIT 1"),
            {"line1": line1, "city": city},
        ).first()
        if existing is not None:
            return int(existing.id)
        self._session.execute(
            text(
                "INSERT INTO address (line1, line2, city, country, postal_code) "
                "VALUES (:line1, NULL, :city, 'United Kingdom', 'N/A')"
            ),
            {"line1": line1, "city": city},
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

    def filter(
        self,
        city: str | None = None,
        unit_type_code: str | None = None,
        status: str | None = None,
        search: str | None = None,
    ) -> list[ApartmentRecord]:
        query = (
            "SELECT au.id, au.building_id, au.unit_type_id, au.unit_number, au.floor, "
            "au.rooms, au.square_feet, au.monthly_rent, au.status, "
            "b.building_name, a.line1, a.city, ut.code AS unit_type_code "
            "FROM apartment_unit au "
            "JOIN building b ON b.id = au.building_id "
            "JOIN address a ON a.id = b.address_id "
            "JOIN unit_type ut ON ut.id = au.unit_type_id "
            "WHERE 1=1 "
        )
        params: dict[str, object] = {}
        if city:
            query += "AND a.city = :city "
            params["city"] = city
        if unit_type_code:
            query += "AND ut.code = :unit_type_code "
            params["unit_type_code"] = unit_type_code
        if status:
            query += "AND au.status = :status "
            params["status"] = status
        if search and search.strip():
            query += "AND (au.unit_number LIKE :search OR b.building_name LIKE :search OR a.line1 LIKE :search) "
            params["search"] = f"%{search.strip()}%"
        query += "ORDER BY au.unit_number"

        rows = self._session.execute(text(query), params).all()
        return [
            ApartmentRecord(
                id=int(r.id),
                building_id=int(r.building_id),
                unit_type_id=int(r.unit_type_id),
                unit_number=str(r.unit_number),
                floor=int(r.floor) if r.floor is not None else None,
                rooms=int(r.rooms),
                square_feet=float(r.square_feet) if r.square_feet is not None else None,
                monthly_rent=float(r.monthly_rent),
                status=str(r.status),
                building_name=str(r.building_name),
                line1=str(r.line1),
                city=str(r.city),
                unit_type_code=str(r.unit_type_code),
            )
            for r in rows
        ]

    def get_by_id(self, apartment_id: int) -> ApartmentRecord | None:
        rows = self._session.execute(
            text(
                "SELECT au.id, au.building_id, au.unit_type_id, au.unit_number, au.floor, "
                "au.rooms, au.square_feet, au.monthly_rent, au.status, "
                "b.building_name, a.line1, a.city, ut.code AS unit_type_code "
                "FROM apartment_unit au "
                "JOIN building b ON b.id = au.building_id "
                "JOIN address a ON a.id = b.address_id "
                "JOIN unit_type ut ON ut.id = au.unit_type_id "
                "WHERE au.id = :id"
            ),
            {"id": apartment_id},
        ).first()
        if rows is None:
            return None
        r = rows
        return ApartmentRecord(
            id=int(r.id),
            building_id=int(r.building_id),
            unit_type_id=int(r.unit_type_id),
            unit_number=str(r.unit_number),
            floor=int(r.floor) if r.floor is not None else None,
            rooms=int(r.rooms),
            square_feet=float(r.square_feet) if r.square_feet is not None else None,
            monthly_rent=float(r.monthly_rent),
            status=str(r.status),
            building_name=str(r.building_name),
            line1=str(r.line1),
            city=str(r.city),
            unit_type_code=str(r.unit_type_code),
        )

    def create(
        self,
        building_id: int,
        unit_type_id: int,
        unit_number: str,
        floor: int | None,
        rooms: int,
        square_feet: float,
        monthly_rent: float,
        status: str,
    ) -> int:
        self._session.execute(
            text(
                "INSERT INTO apartment_unit "
                "(building_id, unit_type_id, unit_number, floor, rooms, square_feet, monthly_rent, status) "
                "VALUES (:building_id, :unit_type_id, :unit_number, :floor, :rooms, :square_feet, :monthly_rent, :status)"
            ),
            {
                "building_id": building_id,
                "unit_type_id": unit_type_id,
                "unit_number": unit_number,
                "floor": floor,
                "rooms": rooms,
                "square_feet": square_feet,
                "monthly_rent": monthly_rent,
                "status": status,
            },
        )
        new_id = self._session.execute(text("SELECT LAST_INSERT_ID() AS id")).scalar_one()
        return int(new_id)

    def update(
        self,
        apartment_id: int,
        unit_type_id: int,
        unit_number: str,
        floor: int | None,
        rooms: int,
        square_feet: float,
        monthly_rent: float,
        status: str,
    ) -> None:
        self._session.execute(
            text(
                "UPDATE apartment_unit "
                "SET unit_type_id = :unit_type_id, unit_number = :unit_number, floor = :floor, "
                "rooms = :rooms, square_feet = :square_feet, monthly_rent = :monthly_rent, status = :status "
                "WHERE id = :id"
            ),
            {
                "id": apartment_id,
                "unit_type_id": unit_type_id,
                "unit_number": unit_number,
                "floor": floor,
                "rooms": rooms,
                "square_feet": square_feet,
                "monthly_rent": monthly_rent,
                "status": status,
            },
        )

    def delete(self, apartment_id: int) -> None:
        self._session.execute(
            text("DELETE FROM apartment_unit WHERE id = :id"),
            {"id": apartment_id},
        )
