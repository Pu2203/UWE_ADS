from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from src.core.enums import ApartmentStatus
from src.core.exceptions import DuplicateError, NotFoundError, OperationNotAllowedError, ValidationError
from src.database.session_manager import get_session
from src.repositories.apartment_repository import ApartmentRepository


@dataclass
class ApartmentData:
    unit_number: str
    building_name: str
    address_line: str
    city_id: int
    apartment_type: str
    bedrooms: int
    bathrooms: int
    square_feet: int
    monthly_rent: Decimal
    status: str
    floor: int | None = None
    furnishing_type: str | None = None
    parking_type: str | None = None
    council_tax_band: str | None = None
    max_tenants: int = 1
    description: str | None = None
    is_student_only: bool = False

    @property
    def apartment_num(self) -> str:
        return self.unit_number

    @property
    def property_type(self) -> str:
        return self.apartment_type

    @property
    def max_tenant(self) -> int:
        return self.max_tenants

    @property
    def price(self) -> Decimal:
        return self.monthly_rent

    @property
    def occupancy_status(self) -> str:
        return self.status

    def is_available(self) -> bool:
        return self.status == "AVAILABLE"


@dataclass
class ApartmentRow:
    id: int
    unit_number: str
    building_name: str
    city_name: str
    apartment_type: str
    bedrooms: int
    bathrooms: int
    square_feet: int
    monthly_rent: Decimal
    status: str
    floor: int | None = None
    furnishing_type: str | None = None
    parking_type: str | None = None
    council_tax_band: str | None = None
    max_tenants: int = 1
    description: str | None = None
    is_student_only: bool = False

    @property
    def apartment_num(self) -> str:
        return self.unit_number

    @property
    def property_type(self) -> str:
        return self.apartment_type

    @property
    def max_tenant(self) -> int:
        return self.max_tenants

    @property
    def price(self) -> Decimal:
        return self.monthly_rent

    @property
    def occupancy_status(self) -> str:
        return self.status

    def is_available(self) -> bool:
        return self.status == "AVAILABLE"

class ApartmentService:
    ALLOWED_GLOBAL_SETTING_ROLES = {"admin", "manager"}
    DEFAULT_BUILDING_NAME = "Unnamed Building"

    def can_manage_global_settings(self, role: str) -> bool:
        return role.strip().lower() in self.ALLOWED_GLOBAL_SETTING_ROLES if role else False

    def add_city(self, city_name: str, user_role: str) -> tuple[int, str]:
        if not self.can_manage_global_settings(user_role):
            raise OperationNotAllowedError("Only Admin or Manager can add cities.")
        normalized_city = city_name.strip()
        if not normalized_city:
            raise ValidationError("City name is required.")
        with get_session() as session:
            repo = ApartmentRepository(session)
            if repo.city_exists(normalized_city):
                raise DuplicateError(f"City '{normalized_city}' already exists.")
            city_id = repo.create_city(normalized_city)
            return city_id, normalized_city

    def add_apartment_type(
        self,
        apartment_type_code: str,
        user_role: str,
        description: str | None = None,
    ) -> tuple[int, str]:
        if not self.can_manage_global_settings(user_role):
            raise OperationNotAllowedError("Only Admin or Manager can add apartment types.")

        normalized = apartment_type_code.strip().upper().replace(" ", "_")
        if not normalized:
            raise ValidationError("Apartment type code is required.")

        with get_session() as session:
            repo = ApartmentRepository(session)
            if repo.get_apartment_type_id(normalized) is not None:
                raise DuplicateError(f"Apartment type '{normalized}' already exists.")
            new_id = repo.create_apartment_type(normalized, description)
            return new_id, normalized

    def add_status_option(self, status_code: str, user_role: str) -> str:
        if not self.can_manage_global_settings(user_role):
            raise OperationNotAllowedError("Only Admin or Manager can add status options.")

        normalized = status_code.strip().upper().replace(" ", "_")
        if not normalized:
            raise ValidationError("Status code is required.")

        allowed_values = {status.value for status in ApartmentStatus}
        if normalized not in allowed_values:
            allowed = ", ".join(sorted(allowed_values))
            raise ValidationError(f"Status must be one of: {allowed}")
        return normalized

    def list_apartments(
        self,
        city_id: int | None = None,
        apartment_type: str | None = None,
        status: str | None = None,
        search: str | None = None,
    ) -> list[ApartmentRow]:
        with get_session() as session:
            repo = ApartmentRepository(session)
            city_name = repo.get_city_name_by_address_id(city_id) if city_id else None
            apartments = repo.filter(
                city=city_name,
                apartment_type_code=apartment_type,
                status=status,
                search=search,
            )
            return [
                ApartmentRow(
                    id=a.id,
                    unit_number=a.apartment_number,
                    building_name=a.building_name,
                    city_name=a.city,
                    apartment_type=a.apartment_type_code,
                    bedrooms=a.bedrooms,
                    bathrooms=a.bathrooms,
                    floor=a.floor,
                    furnishing_type=a.furnishing_type,
                    parking_type=a.parking_type,
                    council_tax_band=a.council_tax_band,
                    square_feet=int(a.square_feet or 0),
                    max_tenants=a.max_tenants,
                    monthly_rent=Decimal(str(a.monthly_rent)),
                    status=a.occupancy_status,
                    description=a.description,
                    is_student_only=bool(getattr(a, "is_student_only", False)),
                )
                for a in apartments
            ]

    def get_by_id(self, apartment_id: int) -> ApartmentData:
        with get_session() as session:
            repo = ApartmentRepository(session)
            a = repo.get_by_id(apartment_id)
            if a is None:
                raise NotFoundError(f"Apartment {apartment_id} not found")
            cities = repo.list_cities()
            city_id = next((c_id for c_id, c_name in cities if c_name == a.city), cities[0][0] if cities else 0)
            return ApartmentData(
                unit_number=a.apartment_number,
                building_name=a.building_name,
                address_line=a.line1,
                city_id=city_id,
                apartment_type=a.apartment_type_code,
                bedrooms=a.bedrooms,
                bathrooms=a.bathrooms,
                floor=a.floor,
                furnishing_type=a.furnishing_type,
                parking_type=a.parking_type,
                council_tax_band=a.council_tax_band,
                square_feet=int(a.square_feet or 0),
                max_tenants=a.max_tenants,
                monthly_rent=Decimal(str(a.monthly_rent)),
                status=a.occupancy_status,
                description=a.description,
                is_student_only=bool(getattr(a, "is_student_only", False)),
            )

    def get_cities(self) -> list[tuple[int, str]]:
        with get_session() as session:
            repo = ApartmentRepository(session)
            return repo.list_cities()

    def create_apartment(self, data: ApartmentData) -> int:
        address_line = data.address_line.strip()
        if not address_line:
            raise ValidationError("Address is required.")

        building_name = data.building_name.strip() or self.DEFAULT_BUILDING_NAME
        apartment_type_code = data.apartment_type.strip().upper().replace(" ", "_")
        with get_session() as session:
            repo = ApartmentRepository(session)
            office_id = repo.get_default_office_id()
            if office_id is None:
                raise NotFoundError("No office found. Create an office before adding apartments.")
            city_name = repo.get_city_name_by_address_id(data.city_id)
            if city_name is None:
                raise NotFoundError("Selected city was not found.")
            apartment_type_id = repo.get_apartment_type_id(apartment_type_code)
            if apartment_type_id is None:
                raise NotFoundError(f"Apartment type '{apartment_type_code}' was not found.")

            address_id = repo.get_or_create_address(address_line, city_name)
            building_id = repo.get_or_create_building(office_id, address_id, building_name)
            apartment_number = data.unit_number.strip() or repo.generate_apartment_number(building_id)
            return repo.create(
                building_id=building_id,
                apartment_type_id=apartment_type_id,
                apartment_number=apartment_number,
                floor=data.floor,
                bedrooms=data.bedrooms,
                bathrooms=data.bathrooms,
                furnishing_type=data.furnishing_type,
                parking_type=data.parking_type,
                council_tax_band=data.council_tax_band,
                square_feet=float(data.square_feet),
                max_tenants=data.max_tenants,
                monthly_rent=float(data.monthly_rent),
                occupancy_status=data.status,
                description=data.description,
                is_student_only=data.is_student_only,
            )

    def update_apartment(self, apartment_id: int, data: ApartmentData) -> None:
        address_line = data.address_line.strip()
        if not address_line:
            raise ValidationError("Address is required.")

        apartment_type_code = data.apartment_type.strip().upper().replace(" ", "_")
        with get_session() as session:
            repo = ApartmentRepository(session)
            existing = repo.get_by_id(apartment_id)
            if existing is None:
                raise NotFoundError(f"Apartment {apartment_id} not found")
            apartment_type_id = repo.get_apartment_type_id(apartment_type_code)
            if apartment_type_id is None:
                raise NotFoundError(f"Apartment type '{apartment_type_code}' was not found.")

            repo.update(
                apartment_id=apartment_id,
                apartment_type_id=apartment_type_id,
                apartment_number=data.unit_number.strip() or existing.apartment_number,
                floor=data.floor if data.floor is not None else existing.floor,
                bedrooms=data.bedrooms,
                bathrooms=data.bathrooms,
                furnishing_type=data.furnishing_type,
                parking_type=data.parking_type,
                council_tax_band=data.council_tax_band,
                square_feet=float(data.square_feet),
                max_tenants=data.max_tenants,
                monthly_rent=float(data.monthly_rent),
                occupancy_status=data.status,
                description=data.description,
                is_student_only=data.is_student_only,
            )

    def delete_apartment(self, apartment_id: int) -> None:
        with get_session() as session:
            repo = ApartmentRepository(session)
            apartment = repo.get_by_id(apartment_id)
            if apartment is None:
                raise NotFoundError(f"Apartment {apartment_id} not found")
            if apartment.occupancy_status == "OCCUPIED":
                raise OperationNotAllowedError(
                    "Cannot delete an occupied apartment. End the active lease first."
                )
            repo.delete(apartment_id)
