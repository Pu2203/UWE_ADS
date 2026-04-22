"""GUI tests for the tenant add/edit form.
Author: Aceline - 24019399
"""
from __future__ import annotations

from datetime import date

import pytest
from PySide6.QtCore import Qt, QDate

from src.views.tenent.tenant_form_view import TenantFormView
from src.services.tenant_service import TenantRow


@pytest.fixture
def add_form(qtbot):
    """Create an empty add-tenant form."""
    dialog = TenantFormView()
    qtbot.addWidget(dialog)
    return dialog


@pytest.fixture
def edit_form(qtbot):
    """Create a pre-filled edit-tenant form."""
    tenant = TenantRow(
        id=1,
        first_name="Alice",
        last_name="Smith",
        email="alice@example.com",
        phone="07123456789",
        occupation="Engineer",
        dob=date(2000, 1, 15),
        status="ACTIVE",
    )
    dialog = TenantFormView(tenant=tenant)
    qtbot.addWidget(dialog)
    return dialog


class TestAddTenantForm:
    def test_form_opens_with_empty_fields(self, add_form):
        """New form should have empty input fields."""
        assert add_form._first_name_input.text() == ""
        assert add_form._last_name_input.text() == ""
        assert add_form._email_input.text() == ""
        assert add_form._phone_input.text() == ""
        assert add_form._ni_input.text() == ""
        assert add_form._ni_input.isEnabled()

    def test_window_title_says_add(self, add_form):
        """Title should say Add Tenant for new form."""
        assert add_form.windowTitle() == "Add Tenant"

    def test_filling_valid_data_returns_correct_dict(self, add_form, qtbot):
        """Filling all fields and calling get_data should return correct values."""
        qtbot.keyClicks(add_form._first_name_input, "Bob")
        qtbot.keyClicks(add_form._last_name_input, "Jones")
        qtbot.keyClicks(add_form._email_input, "bob@example.com")
        qtbot.keyClicks(add_form._phone_input, "07999888777")
        qtbot.keyClicks(add_form._ni_input, "CD654321B")
        add_form._dob_input.setDate(QDate(1995, 6, 15))
        qtbot.keyClicks(add_form._occupation_input, "Plumber")

        data = add_form.get_data()

        assert data["first_name"] == "Bob"
        assert data["last_name"] == "Jones"
        assert data["email"] == "bob@example.com"
        assert data["phone"] == "07999888777"
        assert data["ni_number"] == "CD654321B"
        assert data["dob"] == "1995-06-15"
        assert data["occupation"] == "Plumber"

    def test_empty_first_name_shows_warning(self, add_form, qtbot, monkeypatch):
        """Clicking OK with empty first name should not accept."""
        monkeypatch.setattr(
            "src.views.tenent.tenant_form_view.QMessageBox.warning",
            lambda *args, **kwargs: None,
        )
        qtbot.keyClicks(add_form._email_input, "x@x.com")
        qtbot.keyClicks(add_form._phone_input, "07123456789")
        qtbot.keyClicks(add_form._ni_input, "AB123456C")

        add_form._on_accept()

        # Dialog should NOT have accepted (first name empty)
        assert add_form.result() != TenantFormView.DialogCode.Accepted

    def test_empty_ni_shows_warning(self, add_form, qtbot, monkeypatch):
        """Clicking OK with empty NI should not accept."""
        monkeypatch.setattr(
            "src.views.tenent.tenant_form_view.QMessageBox.warning",
            lambda *args, **kwargs: None,
        )
        qtbot.keyClicks(add_form._first_name_input, "Alice")
        qtbot.keyClicks(add_form._last_name_input, "Smith")
        qtbot.keyClicks(add_form._email_input, "a@b.com")
        qtbot.keyClicks(add_form._phone_input, "07123456789")

        add_form._on_accept()

        assert add_form.result() != TenantFormView.DialogCode.Accepted


class TestEditTenantForm:
    def test_window_title_says_edit(self, edit_form):
        """Title should say Edit Tenant."""
        assert edit_form.windowTitle() == "Edit Tenant"

    def test_fields_pre_populated(self, edit_form):
        """Edit form should be pre-filled with tenant data."""
        assert edit_form._first_name_input.text() == "Alice"
        assert edit_form._last_name_input.text() == "Smith"
        assert edit_form._email_input.text() == "alice@example.com"
        assert edit_form._phone_input.text() == "07123456789"
        assert edit_form._occupation_input.text() == "Engineer"

    def test_ni_disabled_on_edit(self, edit_form):
        """NI number field should be disabled in edit mode."""
        assert not edit_form._ni_input.isEnabled()

    def test_name_disabled_on_edit(self, edit_form):
        """First and last name should be disabled in edit mode."""
        assert not edit_form._first_name_input.isEnabled()
        assert not edit_form._last_name_input.isEnabled()

    def test_edit_get_data_excludes_ni(self, edit_form):
        """get_data in edit mode should not include ni_number."""
        data = edit_form.get_data()
        assert "ni_number" not in data