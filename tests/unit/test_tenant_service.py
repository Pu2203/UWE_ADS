"""Unit tests for TenantService.
Author: Aceline - 24019399
"""
from __future__ import annotations

from datetime import date
from unittest.mock import MagicMock, patch

import pytest

from src.core.exceptions import DuplicateError, NotFoundError, ValidationError
from src.services.tenant_service import TenantService


@pytest.fixture
def service():
    """Create a TenantService (no args needed — sessions managed internally)."""
    return TenantService()


@pytest.fixture
def mock_repo():
    """Create a mock TenantRepository."""
    return MagicMock()


@pytest.fixture
def mock_session(mock_repo):
    """Patch get_session to yield a mock, and patch TenantRepository."""
    mock_sess = MagicMock()

    # Make get_session() work as a context manager
    session_cm = MagicMock()
    session_cm.__enter__ = MagicMock(return_value=mock_sess)
    session_cm.__exit__ = MagicMock(return_value=False)

    with patch("src.services.tenant_service.get_session", return_value=session_cm), \
         patch("src.services.tenant_service.TenantRepository", return_value=mock_repo):
        yield mock_repo


# ── Valid tenant data helper ────────────────────────────

VALID_TENANT = {
    "first_name": "Alice",
    "last_name": "Smith",
    "email": "alice@example.com",
    "phone": "07123456789",
    "ni_number": "AB123456C",
    "created_by_employee_id": 1,
    "dob": "2000-01-15",
    "occupation": "Engineer",
}


class TestRegisterTenant:
    def test_valid_registration_succeeds(self, service, mock_session):
        """Registration with valid data should create tenant + profile."""
        mock_session.find_by_ni_hash.return_value = None
        mock_session.find_by_email.return_value = None

        def set_id(tenant):
            tenant.id = 1
            return tenant
        mock_session.add.side_effect = set_id

        result = service.register_tenant(**VALID_TENANT)

        assert result == 1
        mock_session.add.assert_called_once()
        mock_session.add_profile.assert_called_once()

    def test_duplicate_ni_raises(self, service, mock_session):
        """Registration should fail if NI number already exists."""
        existing = MagicMock()
        existing.tenant_id = 99
        mock_session.find_by_ni_hash.return_value = existing

        with pytest.raises(DuplicateError, match="NI number already exists"):
            service.register_tenant(**VALID_TENANT)

    def test_duplicate_email_raises(self, service, mock_session):
        """Registration should fail if email already exists."""
        existing = MagicMock()
        existing.tenant_id = 99
        mock_session.find_by_ni_hash.return_value = None
        mock_session.find_by_email.return_value = existing

        with pytest.raises(DuplicateError, match="email"):
            service.register_tenant(**VALID_TENANT)

    def test_invalid_email_raises(self, service):
        """Registration should fail with invalid email."""
        data = {**VALID_TENANT, "email": "not-an-email"}
        with pytest.raises(ValidationError, match="Invalid email"):
            service.register_tenant(**data)

    def test_invalid_ni_raises(self, service):
        """Registration should fail with invalid NI format."""
        data = {**VALID_TENANT, "ni_number": "INVALID"}
        with pytest.raises(ValidationError, match="Invalid NI number"):
            service.register_tenant(**data)

    def test_invalid_phone_raises(self, service):
        """Registration should fail with invalid phone."""
        data = {**VALID_TENANT, "phone": "abc"}
        with pytest.raises(ValidationError, match="Invalid phone"):
            service.register_tenant(**data)

    def test_empty_first_name_raises(self, service):
        """Registration should fail if first name is empty."""
        data = {**VALID_TENANT, "first_name": ""}
        with pytest.raises(ValidationError, match="First name is required"):
            service.register_tenant(**data)

    def test_underage_dob_raises(self, service):
        """Registration should fail if tenant is under 18."""
        data = {**VALID_TENANT, "dob": "2015-06-01"}
        with pytest.raises(ValidationError, match="at least 18"):
            service.register_tenant(**data)

    def test_no_dob_is_allowed(self, service, mock_session):
        """DOB is optional — registration should succeed without it."""
        data = {**VALID_TENANT, "dob": None}
        mock_session.find_by_ni_hash.return_value = None
        mock_session.find_by_email.return_value = None

        def set_id(tenant):
            tenant.id = 1
            return tenant
        mock_session.add.side_effect = set_id

        result = service.register_tenant(**data)
        assert result == 1


class TestGetTenant:
    def test_existing_tenant_returns_data(self, service, mock_session):
        """Should return a TenantRow."""
        tenant = MagicMock()
        tenant.id = 1
        tenant.status = "ACTIVE"
        profile = MagicMock()
        profile.first_name = "Alice"
        profile.last_name = "Smith"
        profile.email = "alice@example.com"
        profile.phone = "07123456789"
        profile.occupation = "Engineer"
        profile.dob = date(2000, 1, 15)
        mock_session.get_tenant_with_profile.return_value = {
            "tenant": tenant, "profile": profile
        }

        result = service.get_tenant(1)
        assert result.first_name == "Alice"
        assert result.status == "ACTIVE"

    def test_missing_tenant_raises(self, service, mock_session):
        """Should raise NotFoundError for unknown ID."""
        mock_session.get_tenant_with_profile.return_value = None

        with pytest.raises(NotFoundError, match="not found"):
            service.get_tenant(999)


class TestUpdateContactDetails:
    def test_update_email_succeeds(self, service, mock_session):
        """Should update email when valid and not taken."""
        profile = MagicMock()
        profile.tenant_id = 1
        mock_session.get_profile.return_value = profile
        mock_session.find_by_email.return_value = None

        service.update_contact_details(1, email="new@example.com")
        assert profile.email == "new@example.com"

    def test_update_email_taken_by_other_raises(self, service, mock_session):
        """Should raise DuplicateError if email belongs to another tenant."""
        profile = MagicMock()
        profile.tenant_id = 1
        other = MagicMock()
        other.tenant_id = 2
        mock_session.get_profile.return_value = profile
        mock_session.find_by_email.return_value = other

        with pytest.raises(DuplicateError, match="already in use"):
            service.update_contact_details(1, email="taken@example.com")

    def test_update_missing_tenant_raises(self, service, mock_session):
        """Should raise NotFoundError if tenant doesn't exist."""
        mock_session.get_profile.return_value = None

        with pytest.raises(NotFoundError):
            service.update_contact_details(999, phone="07999999999")


class TestStatusManagement:
    def test_deactivate_succeeds(self, service, mock_session):
        """Should set status to INACTIVE."""
        tenant = MagicMock()
        mock_session.get_by_id.return_value = tenant

        service.deactivate_tenant(1)
        assert tenant.status == "INACTIVE"

    def test_deactivate_missing_raises(self, service, mock_session):
        """Should raise NotFoundError."""
        mock_session.get_by_id.return_value = None

        with pytest.raises(NotFoundError):
            service.deactivate_tenant(999)

    def test_blacklist_succeeds(self, service, mock_session):
        """Should set status to BLACKLISTED."""
        tenant = MagicMock()
        mock_session.get_by_id.return_value = tenant

        service.blacklist_tenant(1)
        assert tenant.status == "BLACKLISTED"

    def test_reactivate_blacklisted_raises(self, service, mock_session):
        """Cannot reactivate a blacklisted tenant."""
        tenant = MagicMock()
        tenant.status = "BLACKLISTED"
        mock_session.get_by_id.return_value = tenant

        with pytest.raises(ValidationError, match="blacklisted"):
            service.reactivate_tenant(1)

    def test_reactivate_inactive_succeeds(self, service, mock_session):
        """Should set INACTIVE tenant back to ACTIVE."""
        tenant = MagicMock()
        tenant.status = "INACTIVE"
        mock_session.get_by_id.return_value = tenant

        service.reactivate_tenant(1)
        assert tenant.status == "ACTIVE"