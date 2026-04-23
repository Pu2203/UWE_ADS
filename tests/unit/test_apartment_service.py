"""Author: Quang - 25037726"""

from __future__ import annotations

import sys
import types
from decimal import Decimal
from types import SimpleNamespace

import pytest

_fake_session_manager = types.ModuleType("src.database.session_manager")
_fake_session_manager.get_session = lambda: None
sys.modules.setdefault("src.database.session_manager", _fake_session_manager)

import src.services.apartment_service as apartment_service_module
from src.core.exceptions import DuplicateError, NotFoundError, OperationNotAllowedError, ValidationError
from src.services.apartment_service import ApartmentData
from src.services.apartment_service import ApartmentService


class _FakeSession:
    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False


class _FakeRepo:
    def __init__(self, apartment=None, apartments=None):
        self._apartment = apartment
        self._apartments = apartments or []
        self.created_payload = None
        self.updated_payload = None
        self.deleted_id = None
        self.city_exists_result = False
        self.apartment_type_id_result = None
        self.last_filter_kwargs = {}
        self.office_address_and_city = (100, "Bristol")
        self.office_id_for_apartment = 5
        self.apartment_number_exists_result = False
        self.occupant_labels = ["Jane Doe (#3)"]
        self.maintenance_counts = (4, 2)


    def list_cities(self):
        return [(1, "Bristol"), (2, "Cardiff")]

    def get_city_name_by_address_id(self, address_id):
        mapping = {1: "Bristol", 2: "Cardiff"}
        return mapping.get(address_id)

    def get_apartment_type_id(self, code):
        if self.apartment_type_id_result is not None:
            return self.apartment_type_id_result
        mapping = {"ONE_BED": 11, "TWO_BED": 12}
        return mapping.get(code)

    def create_apartment_type(self, code, description=None):
        self.created_type = (code, description)
        return 77

    def get_default_office_id(self):
        return 5

    def get_office_id_by_city(self, _city):
        return 5

    def get_office_address_and_city(self, _office_id):
        return self.office_address_and_city

    def get_office_id_for_apartment(self, _apartment_id):
        return self.office_id_for_apartment

    def get_or_create_address(self, line1, city):
        return 100

    def city_exists(self, _city):
        return self.city_exists_result

    def create_city(self, city):
        self.created_city = city
        return 66

    def get_or_create_building(self, office_id, address_id, building_name):
        return 200

    def generate_apartment_number(self, _building_id):
        return "AUTO-001"

    def apartment_number_exists_in_building(
        self,
        building_id,
        apartment_number,
        exclude_apartment_id=None,
    ):
        _ = (building_id, apartment_number, exclude_apartment_id)
        return self.apartment_number_exists_result

    def filter(self, **_kwargs):
        self.last_filter_kwargs = dict(_kwargs)
        return self._apartments

    def get_by_id(self, _apartment_id):
        return self._apartment

    def list_current_occupant_labels(self, _apartment_id):
        return list(self.occupant_labels)

    def get_maintenance_request_counts(self, _apartment_id):
        return self.maintenance_counts

    def create(self, **kwargs):
        self.created_payload = kwargs
        return 999

    def update(self, **kwargs):
        self.updated_payload = kwargs

    def delete(self, apartment_id):
        self.deleted_id = apartment_id


def _sample_apartment_data() -> ApartmentData:
    return ApartmentData(
        unit_number="A-101",
        building_name="Riverside",
        address_line="12 Station Road",
        city_id=1,
        apartment_type="ONE_BED",
        bedrooms=2,
        bathrooms=1,
        square_feet=560,
        monthly_rent=Decimal("900.00"),
        status="AVAILABLE",
    )


def test_list_apartments_maps_repo_entities_to_rows(monkeypatch):
    service = ApartmentService()
    fake_entities = [
        SimpleNamespace(
            id=1,
            apartment_number="A-101",
            building_name="Riverside",
            city="Bristol",
            apartment_type_code="ONE_BED",
            bedrooms=2,
            bathrooms=1,
            floor=3,
            furnishing_type="Furnished",
            parking_type="Allocated",
            council_tax_band="C",
            square_feet=560,
            max_tenants=2,
            active_tenants=1,
            monthly_rent=900,
            occupancy_status="AVAILABLE",
            description="Sample apartment",
        )
    ]
    fake_repo = _FakeRepo(apartments=fake_entities)

    monkeypatch.setattr(apartment_service_module, "get_session", lambda: _FakeSession())
    monkeypatch.setattr(apartment_service_module, "ApartmentRepository", lambda _s: fake_repo)

    rows = service.list_apartments(
        city_id=1,
        apartment_type="ONE_BED",
        status="AVAILABLE",
        search="A",
        user_role="front-desk",
        user_office_id=5,
    )

    assert len(rows) == 1
    assert rows[0].id == 1
    assert rows[0].city_name == "Bristol"
    assert rows[0].apartment_type == "ONE_BED"
    assert rows[0].max_tenants == 2
    assert rows[0].available_tenants == 1
    assert fake_repo.last_filter_kwargs["office_id"] == 5


def test_get_by_id_raises_when_missing(monkeypatch):
    service = ApartmentService()
    fake_repo = _FakeRepo(apartment=None)

    monkeypatch.setattr(apartment_service_module, "get_session", lambda: _FakeSession())
    monkeypatch.setattr(apartment_service_module, "ApartmentRepository", lambda _s: fake_repo)

    with pytest.raises(NotFoundError):
        service.get_by_id(999)


def test_get_detail_by_id_includes_occupants_and_maintenance_counts(monkeypatch):
    service = ApartmentService()
    apartment = SimpleNamespace(
        id=9,
        building_name="Riverside",
        line1="12 Station Road",
        city="Bristol",
        apartment_type_code="ONE_BED",
        apartment_number="A-101",
        bedrooms=2,
        bathrooms=1,
        floor=3,
        furnishing_type="Furnished",
        parking_type="Allocated",
        council_tax_band="C",
        square_feet=560,
        max_tenants=3,
        active_tenants=2,
        monthly_rent=900,
        occupancy_status="OCCUPIED",
        description="Sample apartment",
        is_student_only=False,
    )
    fake_repo = _FakeRepo(apartment=apartment)
    fake_repo.occupant_labels = ["Jane Doe (#3)", "John Smith (#4)"]
    fake_repo.maintenance_counts = (5, 2)

    monkeypatch.setattr(apartment_service_module, "get_session", lambda: _FakeSession())
    monkeypatch.setattr(apartment_service_module, "ApartmentRepository", lambda _s: fake_repo)

    detail = service.get_detail_by_id(9, user_role="front-desk", user_office_id=5)

    assert detail.unit_number == "A-101"
    assert detail.city_name == "Bristol"
    assert detail.active_tenants == 2
    assert detail.available_tenants == 1
    assert detail.occupant_labels == ["Jane Doe (#3)", "John Smith (#4)"]
    assert detail.total_maintenance_requests == 5
    assert detail.open_maintenance_requests == 2


def test_create_apartment_returns_new_id(monkeypatch):
    service = ApartmentService()
    fake_repo = _FakeRepo()

    monkeypatch.setattr(apartment_service_module, "get_session", lambda: _FakeSession())
    monkeypatch.setattr(apartment_service_module, "ApartmentRepository", lambda _s: fake_repo)

    apartment_id = service.create_apartment(_sample_apartment_data())

    assert apartment_id == 999
    assert fake_repo.created_payload is not None
    assert fake_repo.created_payload["apartment_number"] == "A-101"


def test_create_apartment_allows_blank_unit_and_building(monkeypatch):
    service = ApartmentService()
    fake_repo = _FakeRepo()
    data = _sample_apartment_data()
    data.unit_number = ""
    data.building_name = ""
    data.is_student_only = True

    monkeypatch.setattr(apartment_service_module, "get_session", lambda: _FakeSession())
    monkeypatch.setattr(apartment_service_module, "ApartmentRepository", lambda _s: fake_repo)

    apartment_id = service.create_apartment(data)

    assert apartment_id == 999
    assert fake_repo.created_payload is not None
    assert fake_repo.created_payload["apartment_number"] == "AUTO-001"
    assert fake_repo.created_payload["is_student_only"] is True


def test_create_apartment_rejects_other_city_for_scoped_user(monkeypatch):
    service = ApartmentService()
    fake_repo = _FakeRepo()
    fake_repo.office_address_and_city = (100, "Bristol")
    data = _sample_apartment_data()
    data.city_id = 2

    monkeypatch.setattr(apartment_service_module, "get_session", lambda: _FakeSession())
    monkeypatch.setattr(apartment_service_module, "ApartmentRepository", lambda _s: fake_repo)

    with pytest.raises(OperationNotAllowedError):
        service.create_apartment(data, user_role="front-desk", user_office_id=5)


def test_create_apartment_requires_address(monkeypatch):
    service = ApartmentService()
    fake_repo = _FakeRepo()
    data = _sample_apartment_data()
    data.address_line = "   "

    monkeypatch.setattr(apartment_service_module, "get_session", lambda: _FakeSession())
    monkeypatch.setattr(apartment_service_module, "ApartmentRepository", lambda _s: fake_repo)

    with pytest.raises(ValidationError):
        service.create_apartment(data)


def test_update_apartment_updates_existing_record(monkeypatch):
    service = ApartmentService()
    existing = SimpleNamespace(
        id=5,
        floor=2,
        occupancy_status="AVAILABLE",
        city="Bristol",
        building_name="Old",
        line1="Line",
        apartment_type_code="ONE_BED",
        apartment_number="OLD",
        bedrooms=1,
        bathrooms=1,
        furnishing_type=None,
        parking_type=None,
        council_tax_band=None,
        square_feet=300,
        max_tenants=1,
        monthly_rent=500,
        description=None,
    )
    fake_repo = _FakeRepo(apartment=existing)

    monkeypatch.setattr(apartment_service_module, "get_session", lambda: _FakeSession())
    monkeypatch.setattr(apartment_service_module, "ApartmentRepository", lambda _s: fake_repo)

    service.update_apartment(5, _sample_apartment_data(), user_role="admin")

    assert fake_repo.updated_payload is not None
    assert fake_repo.updated_payload["apartment_id"] == 5
    assert fake_repo.updated_payload["building_id"] == 200
    assert fake_repo.updated_payload["occupancy_status"] == "AVAILABLE"


def test_update_apartment_requires_admin_or_manager(monkeypatch):
    service = ApartmentService()
    existing = SimpleNamespace(
        id=5,
        floor=2,
        occupancy_status="AVAILABLE",
        city="Bristol",
        building_name="Old",
        line1="Line",
        apartment_type_code="ONE_BED",
        apartment_number="OLD",
        bedrooms=1,
        bathrooms=1,
        furnishing_type=None,
        parking_type=None,
        council_tax_band=None,
        square_feet=300,
        max_tenants=1,
        monthly_rent=500,
        description=None,
    )
    fake_repo = _FakeRepo(apartment=existing)

    monkeypatch.setattr(apartment_service_module, "get_session", lambda: _FakeSession())
    monkeypatch.setattr(apartment_service_module, "ApartmentRepository", lambda _s: fake_repo)

    with pytest.raises(OperationNotAllowedError):
        service.update_apartment(5, _sample_apartment_data(), user_role="maintenance")

    assert fake_repo.updated_payload is None


def test_update_apartment_rejects_duplicate_unit_in_target_building(monkeypatch):
    service = ApartmentService()
    existing = SimpleNamespace(
        id=5,
        floor=2,
        occupancy_status="AVAILABLE",
        city="Bristol",
        building_name="Old",
        line1="Line",
        apartment_type_code="ONE_BED",
        apartment_number="A-101",
        bedrooms=1,
        bathrooms=1,
        furnishing_type=None,
        parking_type=None,
        council_tax_band=None,
        square_feet=300,
        max_tenants=1,
        monthly_rent=500,
        description=None,
    )
    fake_repo = _FakeRepo(apartment=existing)
    fake_repo.apartment_number_exists_result = True

    monkeypatch.setattr(apartment_service_module, "get_session", lambda: _FakeSession())
    monkeypatch.setattr(apartment_service_module, "ApartmentRepository", lambda _s: fake_repo)

    with pytest.raises(DuplicateError):
        service.update_apartment(5, _sample_apartment_data(), user_role="admin")


def test_delete_apartment_raises_for_occupied(monkeypatch):
    service = ApartmentService()
    occupied = SimpleNamespace(occupancy_status="OCCUPIED")
    fake_repo = _FakeRepo(apartment=occupied)

    monkeypatch.setattr(apartment_service_module, "get_session", lambda: _FakeSession())
    monkeypatch.setattr(apartment_service_module, "ApartmentRepository", lambda _s: fake_repo)

    with pytest.raises(OperationNotAllowedError):
        service.delete_apartment(10)

    assert fake_repo.deleted_id is None


def test_delete_apartment_deletes_non_occupied(monkeypatch):
    service = ApartmentService()
    apt = SimpleNamespace(occupancy_status="AVAILABLE")
    fake_repo = _FakeRepo(apartment=apt)

    monkeypatch.setattr(apartment_service_module, "get_session", lambda: _FakeSession())
    monkeypatch.setattr(apartment_service_module, "ApartmentRepository", lambda _s: fake_repo)

    service.delete_apartment(10, user_role="manager")

    assert fake_repo.deleted_id == 10


def test_delete_apartment_requires_admin_or_manager(monkeypatch):
    service = ApartmentService()
    apt = SimpleNamespace(occupancy_status="AVAILABLE")
    fake_repo = _FakeRepo(apartment=apt)

    monkeypatch.setattr(apartment_service_module, "get_session", lambda: _FakeSession())
    monkeypatch.setattr(apartment_service_module, "ApartmentRepository", lambda _s: fake_repo)

    with pytest.raises(OperationNotAllowedError):
        service.delete_apartment(10, user_role="front-desk")

    assert fake_repo.deleted_id is None


def test_get_cities_returns_id_name_tuples(monkeypatch):
    service = ApartmentService()
    fake_repo = _FakeRepo()

    monkeypatch.setattr(apartment_service_module, "get_session", lambda: _FakeSession())
    monkeypatch.setattr(apartment_service_module, "ApartmentRepository", lambda _s: fake_repo)

    result = service.get_cities()

    assert result == [(1, "Bristol"), (2, "Cardiff")]


def test_global_settings_permission_for_roles():
    service = ApartmentService()

    assert service.can_manage_global_settings("admin") is True
    assert service.can_manage_global_settings("manager") is True
    assert service.can_manage_global_settings("front-desk") is False


def test_add_city_requires_admin_or_manager(monkeypatch):
    service = ApartmentService()
    fake_repo = _FakeRepo()

    monkeypatch.setattr(apartment_service_module, "get_session", lambda: _FakeSession())
    monkeypatch.setattr(apartment_service_module, "ApartmentRepository", lambda _s: fake_repo)

    with pytest.raises(OperationNotAllowedError):
        service.add_city("Leeds", user_role="front-desk")


def test_add_city_creates_new_city(monkeypatch):
    service = ApartmentService()
    fake_repo = _FakeRepo()

    monkeypatch.setattr(apartment_service_module, "get_session", lambda: _FakeSession())
    monkeypatch.setattr(apartment_service_module, "ApartmentRepository", lambda _s: fake_repo)

    city = service.add_city("Leeds", user_role="manager")

    assert city == (66, "Leeds")
    assert fake_repo.created_city == "Leeds"


def test_add_city_rejects_duplicate(monkeypatch):
    service = ApartmentService()
    fake_repo = _FakeRepo()
    fake_repo.city_exists_result = True

    monkeypatch.setattr(apartment_service_module, "get_session", lambda: _FakeSession())
    monkeypatch.setattr(apartment_service_module, "ApartmentRepository", lambda _s: fake_repo)

    with pytest.raises(DuplicateError):
        service.add_city("Bristol", user_role="admin")


def test_add_apartment_type_creates_type(monkeypatch):
    service = ApartmentService()
    fake_repo = _FakeRepo()

    monkeypatch.setattr(apartment_service_module, "get_session", lambda: _FakeSession())
    monkeypatch.setattr(apartment_service_module, "ApartmentRepository", lambda _s: fake_repo)

    result = service.add_apartment_type("four bed", user_role="admin")

    assert result == (77, "FOUR_BED")
    assert fake_repo.created_type[0] == "FOUR_BED"


def test_add_status_option_validates_enum_and_role():
    service = ApartmentService()

    with pytest.raises(OperationNotAllowedError):
        service.add_status_option("AVAILABLE", user_role="finance")

    with pytest.raises(ValidationError):
        service.add_status_option("NEW_STATUS", user_role="admin")

    assert service.add_status_option("maintenance", user_role="manager") == "MAINTENANCE"
