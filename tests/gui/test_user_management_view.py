"""Author: Quang - 25037726"""

from __future__ import annotations

from datetime import datetime
from datetime import timezone

import pytest

pytest.importorskip("PySide6")

from PySide6.QtWidgets import QPushButton

from src.services.user_service import ManagedUserRow
from src.views.user_management_view import UserManagementView


def _build_row(
    account_id: int,
    reset_status: str | None,
    account_status: str = "ACTIVE",
) -> ManagedUserRow:
    return ManagedUserRow(
        account_id=account_id,
        employee_id=account_id + 100,
        username=f"user{account_id}",
        account_status=account_status,
        first_name="Test",
        last_name="User",
        personal_email=f"user{account_id}@example.com",
        business_email=(
            f"frontdesk{account_id}.user@paragonBristol.com" if account_status == "ACTIVE" else None
        ),
        phone=None,
        employment_status="ACTIVE",
        office_id=7,
        office_name="Head Office",
        city_name="Bristol",
        role_code="FRONT_DESK",
        role_name="Front Desk Staff",
        password_reset_status=reset_status,
        password_reset_requested_at=(
            datetime(2026, 4, 22, 10, 0, tzinfo=timezone.utc) if reset_status else None
        ),
        password_reset_expires_at=(
            datetime(2026, 4, 23, 10, 0, tzinfo=timezone.utc) if reset_status else None
        ),
    )


def test_user_management_separates_pending_and_approved_accounts(qapp):
    _ = qapp
    view = UserManagementView()
    view.load_users([
        _build_row(account_id=100, reset_status=None, account_status="DISABLED"),
        _build_row(account_id=101, reset_status=None),
    ])

    assert view._pending_table.rowCount() == 1
    assert view._approved_table.rowCount() == 1
    assert view._pending_table.item(0, 0).text() == "user100"
    assert view._approved_table.item(0, 0).text() == "user101"


def test_issue_temporary_password_button_enabled_only_for_pending_requests(qapp):
    _ = qapp
    view = UserManagementView()
    view.load_users([
        _build_row(account_id=100, reset_status="PENDING"),
        _build_row(account_id=101, reset_status=None),
    ])

    buttons = {button.text(): button for button in view.findChildren(QPushButton)}
    issue_button = buttons["Issue Temporary Password"]

    view._approved_table.selectRow(0)
    view._on_table_selection_changed(view._approved_table)
    assert issue_button.isEnabled() is True

    view._approved_table.clearSelection()
    view._on_table_selection_changed(view._approved_table)
    assert issue_button.isEnabled() is False


def test_delete_account_button_enabled_for_selected_user(qapp):
    _ = qapp
    view = UserManagementView()
    view.load_users([
        _build_row(account_id=100, reset_status=None, account_status="DISABLED"),
        _build_row(account_id=101, reset_status=None),
    ])

    buttons = {button.text(): button for button in view.findChildren(QPushButton)}
    delete_button = buttons["Delete Account"]

    assert delete_button.isEnabled() is False

    view._approved_table.selectRow(0)
    view._on_table_selection_changed(view._approved_table)
    assert delete_button.isEnabled() is True


def test_approve_button_enabled_only_for_need_approval_accounts(qapp):
    _ = qapp
    view = UserManagementView()
    view.load_users([
        _build_row(account_id=100, reset_status=None, account_status="DISABLED"),
        _build_row(account_id=101, reset_status=None, account_status="ACTIVE"),
    ])

    buttons = {button.text(): button for button in view.findChildren(QPushButton)}
    approve_button = buttons["Approve Account"]

    view._pending_table.selectRow(0)
    view._on_table_selection_changed(view._pending_table)
    assert approve_button.isEnabled() is True

    view._approved_table.selectRow(0)
    view._on_table_selection_changed(view._approved_table)
    assert approve_button.isEnabled() is False


def test_selected_account_id_uses_active_table_selection(qapp):
    _ = qapp
    view = UserManagementView()
    view.load_users([
        _build_row(account_id=100, reset_status=None, account_status="DISABLED"),
        _build_row(account_id=101, reset_status=None, account_status="ACTIVE"),
    ])

    view._pending_table.selectRow(0)
    view._on_table_selection_changed(view._pending_table)
    assert view.selected_account_id() == 100

    view._approved_table.selectRow(0)
    view._on_table_selection_changed(view._approved_table)
    assert view.selected_account_id() == 101

    view._approved_table.clearSelection()
    view._on_table_selection_changed(view._approved_table)
    assert view.selected_account_id() is None
