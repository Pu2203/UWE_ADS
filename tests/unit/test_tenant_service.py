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
def mock_session():
    """Create a mock SQLAlchemy session."""
    session = MagicMock()
    session.commit = MagicMock()
    session.flush = MagicMock()
    return session


@pytest.fixture
def service(mock_session):
    """Create a TenantService with a mocked session."""
    return TenantService(mock_session)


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
    def test_valid_registration_succeeds(self, service):
        """Registration with valid data should create tenant + profile."""
        with patch.object(service._repo, "find_by_ni_hash", return_value=None), \
             patch.object(service._repo, "find_by_email", return_value=None), \
             patch.object(service._repo, "add") as mock_add, \
             patch.object(service._repo, "add_profile") as mock_add_profile:

            # Make add() set an id on the tenant
            def set_id(tenant):
                tenant.id = 1
                return tenant
            mock_add.side_effect = set_id

            result = service.register_tenant(**VALID_TENANT)

            assert result["tenant"] is not None
            assert result["profile"] is not None
            mock_add.assert_called_once()
            mock_add_profile.assert_called_once()

    def test_duplicate_ni_raises(self, service):
        """Registration should fail if NI number already exists."""
        existing = MagicMock()
        existing.tenant_id = 99

        with patch.object(service._repo, "find_by_ni_hash", return_value=existing):
            with pytest.raises(DuplicateError, match="NI number already exists"):
                service.register_tenant(**VALID_TENANT)

    def test_duplicate_email_raises(self, service):
        """Registration should fail if email already exists."""
        existing = MagicMock()
        existing.tenant_id = 99

        with patch.object(service._repo, "find_by_ni_hash", return_value=None), \
             patch.object(service._repo, "find_by_email", return_value=existing):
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

    def test_no_dob_is_allowed(self, service):
        """DOB is optional — registration should succeed without it."""
        data = {**VALID_TENANT, "dob": None}

        with patch.object(service._repo, "find_by_ni_hash", return_value=None), \
             patch.object(service._repo, "find_by_email", return_value=None), \
             patch.object(service._repo, "add") as mock_add, \
             patch.object(service._repo, "add_profile"):

            def set_id(tenant):
                tenant.id = 1
                return tenant
            mock_add.side_effect = set_id

            result = service.register_tenant(**data)
            assert result["tenant"] is not None


class TestGetTenant:
    def test_existing_tenant_returns_data(self, service):
        """Should return tenant + profile dict."""
        expected = {"tenant": MagicMock(), "profile": MagicMock()}
        with patch.object(service._repo, "get_tenant_with_profile", return_value=expected):
            result = service.get_tenant(1)
            assert result == expected

    def test_missing_tenant_raises(self, service):
        """Should raise NotFoundError for unknown ID."""
        with patch.object(service._repo, "get_tenant_with_profile", return_value=None):
            with pytest.raises(NotFoundError, match="not found"):
                service.get_tenant(999)


class TestUpdateContactDetails:
    def test_update_email_succeeds(self, service):
        """Should update email when valid and not taken."""
        profile = MagicMock()
        profile.tenant_id = 1

        with patch.object(service._repo, "get_profile", return_value=profile), \
             patch.object(service._repo, "find_by_email", return_value=None), \
             patch.object(service._repo, "update_profile"):
            result = service.update_contact_details(1, email="new@example.com")
            assert result.email == "new@example.com"

    def test_update_email_taken_by_other_raises(self, service):
        """Should raise DuplicateError if email belongs to another tenant."""
        profile = MagicMock()
        profile.tenant_id = 1
        other = MagicMock()
        other.tenant_id = 2

        with patch.object(service._repo, "get_profile", return_value=profile), \
             patch.object(service._repo, "find_by_email", return_value=other):
            with pytest.raises(DuplicateError, match="already in use"):
                service.update_contact_details(1, email="taken@example.com")

    def test_update_missing_tenant_raises(self, service):
        """Should raise NotFoundError if tenant doesn't exist."""
        with patch.object(service._repo, "get_profile", return_value=None):
            with pytest.raises(NotFoundError):
                service.update_contact_details(999, phone="07999999999")


class TestStatusManagement:
    def test_deactivate_succeeds(self, service):
        """Should set status to INACTIVE."""
        tenant = MagicMock()
        with patch.object(service._repo, "get_by_id", return_value=tenant):
            result = service.deactivate_tenant(1)
            assert result.status == "INACTIVE"

    def test_deactivate_missing_raises(self, service):
        """Should raise NotFoundError."""
        with patch.object(service._repo, "get_by_id", return_value=None):
            with pytest.raises(NotFoundError):
                service.deactivate_tenant(999)

    def test_blacklist_succeeds(self, service):
        """Should set status to BLACKLISTED."""
        tenant = MagicMock()
        with patch.object(service._repo, "get_by_id", return_value=tenant):
            result = service.blacklist_tenant(1)
            assert result.status == "BLACKLISTED"

    def test_reactivate_blacklisted_raises(self, service):
        """Cannot reactivate a blacklisted tenant."""
        tenant = MagicMock()
        tenant.status = "BLACKLISTED"
        with patch.object(service._repo, "get_by_id", return_value=tenant):
            with pytest.raises(ValidationError, match="blacklisted"):
                service.reactivate_tenant(1)

    def test_reactivate_inactive_succeeds(self, service):
        """Should set INACTIVE tenant back to ACTIVE."""
        tenant = MagicMock()
        tenant.status = "INACTIVE"
        with patch.object(service._repo, "get_by_id", return_value=tenant):
            result = service.reactivate_tenant(1)
            assert result.status == "ACTIVE"