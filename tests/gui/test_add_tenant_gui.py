from __future__ import annotations

from datetime import date

import pytest

pytest.importorskip("PySide6")

from PySide6.QtCore import QDate

from src.services.tenant_service import TenantData
from src.services.tenant_service import TenantRow
from src.views.tenent.tenant_form_view import TenantFormView
from src.views.tenent.tenant_list_view import TenantListView


def test_tenant_form_collects_new_tenant_data(qapp):
    _ = qapp
    dialog = TenantFormView()

    dialog._first_name_input.setText("Alice")
    dialog._last_name_input.setText("Smith")
    dialog._email_input.setText("alice@example.com")
    dialog._phone_input.setText("07123 456789")
    dialog._ni_number_input.setText("AB123456C")
    dialog._dob_input.setDate(QDate(2000, 1, 15))
    dialog._occupation_input.setText("Engineer")

    payload = dialog.get_data()

    assert payload.first_name == "Alice"
    assert payload.last_name == "Smith"
    assert payload.ni_number == "AB123456C"
    assert payload.dob == date(2000, 1, 15)
    assert payload.status == "ACTIVE"


def test_tenant_form_edit_mode_keeps_blank_ni(qapp):
    _ = qapp
    dialog = TenantFormView(
        tenant=TenantData(
            tenant_id=9,
            first_name="Alice",
            last_name="Smith",
            email="alice@example.com",
            phone="07123 456789",
            dob=date(2000, 1, 15),
            occupation="Engineer",
            status="INACTIVE",
        ),
        allow_status_edit=True,
    )

    dialog._ni_number_input.setText("")
    payload = dialog.get_data()

    assert payload.tenant_id == 9
    assert payload.ni_number is None
    assert payload.status == "INACTIVE"


def test_tenant_list_updates_action_buttons_from_selection(qapp):
    _ = qapp
    view = TenantListView()
    view.load_data(
        [
            TenantRow(
                id=1,
                full_name="Alice Smith",
                email="alice@example.com",
                phone="07123 456789",
                occupation="Engineer",
                status="ACTIVE",
                active_lease_count=1,
                complaint_count=0,
            ),
            TenantRow(
                id=2,
                full_name="Bob Stone",
                email="bob@example.com",
                phone="07111 222333",
                occupation=None,
                status="INACTIVE",
                active_lease_count=0,
                complaint_count=2,
            ),
        ]
    )
    view.set_permissions(can_manage=True, can_blacklist=True)

    view._table.selectRow(0)
    view._on_selection_changed()
    assert view._edit_btn.isEnabled() is True
    assert view._deactivate_btn.isEnabled() is True
    assert view._reactivate_btn.isEnabled() is False
    assert view._blacklist_btn.isEnabled() is True

    view._table.selectRow(1)
    view._on_selection_changed()
    assert view._deactivate_btn.isEnabled() is False
    assert view._reactivate_btn.isEnabled() is True
