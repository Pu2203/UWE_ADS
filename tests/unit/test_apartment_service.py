from __future__ import annotations

from decimal import Decimal
from types import SimpleNamespace

import pytest

import src.services.apartment_service as apartment_service_module
from src.core.exceptions import NotFoundError, OperationNotAllowedError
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

    def list_cities(self):
        return [(1, "Bristol"), (2, "Cardiff")]

    def get_city_name_by_address_id(self, address_id):
        mapping = {1: "Bristol", 2: "Cardiff"}
        return mapping.get(address_id)

    def get_apartment_type_id(self, code):
        mapping = {"ONE_BED": 11, "TWO_BED": 12}
        return mapping.get(code)

    def get_default_office_id(self):
        return 5

    def get_or_create_address(self, line1, city):
        return 100

    def get_or_create_building(self, office_id, address_id, building_name):
        return 200

    def filter(self, **_kwargs):
        return self._apartments

    def get_by_id(self, _apartment_id):
        return self._apartment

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
            monthly_rent=900,
            occupancy_status="AVAILABLE",
            description="Sample apartment",
        )
    ]
    fake_repo = _FakeRepo(apartments=fake_entities)

    monkeypatch.setattr(apartment_service_module, "get_session", lambda: _FakeSession())
    monkeypatch.setattr(apartment_service_module, "ApartmentRepository", lambda _s: fake_repo)

    rows = service.list_apartments(city_id=1, apartment_type="ONE_BED", status="AVAILABLE", search="A")

    assert len(rows) == 1
    assert rows[0].id == 1
    assert rows[0].city_name == "Bristol"
    assert rows[0].apartment_type == "ONE_BED"


def test_get_by_id_raises_when_missing(monkeypatch):
    service = ApartmentService()
    fake_repo = _FakeRepo(apartment=None)

    monkeypatch.setattr(apartment_service_module, "get_session", lambda: _FakeSession())
    monkeypatch.setattr(apartment_service_module, "ApartmentRepository", lambda _s: fake_repo)

    with pytest.raises(NotFoundError):
        service.get_by_id(999)


def test_create_apartment_returns_new_id(monkeypatch):
    service = ApartmentService()
    fake_repo = _FakeRepo()

    monkeypatch.setattr(apartment_service_module, "get_session", lambda: _FakeSession())
    monkeypatch.setattr(apartment_service_module, "ApartmentRepository", lambda _s: fake_repo)

    apartment_id = service.create_apartment(_sample_apartment_data())

    assert apartment_id == 999
    assert fake_repo.created_payload is not None
    assert fake_repo.created_payload["apartment_number"] == "A-101"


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

    service.update_apartment(5, _sample_apartment_data())

    assert fake_repo.updated_payload is not None
    assert fake_repo.updated_payload["apartment_id"] == 5
    assert fake_repo.updated_payload["occupancy_status"] == "AVAILABLE"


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

    service.delete_apartment(10)

    assert fake_repo.deleted_id == 10


def test_get_cities_returns_id_name_tuples(monkeypatch):
    service = ApartmentService()
    fake_repo = _FakeRepo()

    monkeypatch.setattr(apartment_service_module, "get_session", lambda: _FakeSession())
    monkeypatch.setattr(apartment_service_module, "ApartmentRepository", lambda _s: fake_repo)

    result = service.get_cities()

    assert result == [(1, "Bristol"), (2, "Cardiff")]
