"""Author: Quang - 25037726"""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from src.services.user_service import ManagedUserRow
from src.services.user_service import OfficeDetailRow
from src.services.user_service import OfficeCreateData
from src.services.user_service import OfficeOptionRow
from src.services.user_service import OfficeUpdateData
from src.services.user_service import UserProfileUpdateData


class UserManagementView(QWidget):
    refresh_requested = Signal()
    add_office_requested = Signal()
    edit_office_requested = Signal()
    edit_requested = Signal(int)
    assign_role_requested = Signal(int)
    delete_requested = Signal(int)
    approve_requested = Signal(int)
    issue_temporary_password_requested = Signal(int)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._approved_account_ids: list[int] = []
        self._pending_account_ids: list[int] = []
        self._active_table: QTableWidget | None = None
        self._build_ui()

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(16, 16, 16, 16)
        root.setSpacing(10)

        title = QLabel("User Management")
        title.setStyleSheet("font-size: 18px; font-weight: bold;")
        root.addWidget(title)

        action_bar = QHBoxLayout()
        action_bar.setSpacing(8)
        self._refresh_btn = QPushButton("Refresh")
        self._refresh_btn.clicked.connect(self.refresh_requested)
        action_bar.addWidget(self._refresh_btn)

        self._add_office_btn = QPushButton("Add Office")
        self._add_office_btn.clicked.connect(self.add_office_requested)
        action_bar.addWidget(self._add_office_btn)

        self._edit_office_btn = QPushButton("Edit Office")
        self._edit_office_btn.clicked.connect(self.edit_office_requested)
        action_bar.addWidget(self._edit_office_btn)

        self._approve_btn = QPushButton("Approve Account")
        self._approve_btn.setEnabled(False)
        self._approve_btn.clicked.connect(self._on_approve_clicked)
        action_bar.addWidget(self._approve_btn)

        action_bar.addStretch(1)
        self._count_label = QLabel("")
        action_bar.addWidget(self._count_label)
        root.addLayout(action_bar)

        self._pending_label = QLabel("Need Approval (0)")
        self._pending_label.setStyleSheet("font-weight: bold;")
        root.addWidget(self._pending_label)

        self._pending_table = self._create_user_table()
        root.addWidget(self._pending_table)

        self._approved_label = QLabel("Approved Accounts (0)")
        self._approved_label.setStyleSheet("font-weight: bold;")
        root.addWidget(self._approved_label)

        approved_action_bar = QHBoxLayout()
        approved_action_bar.setSpacing(8)
        self._edit_btn = QPushButton("Edit Profile")
        self._edit_btn.setEnabled(False)
        self._edit_btn.clicked.connect(self._on_edit_clicked)
        approved_action_bar.addWidget(self._edit_btn)

        self._assign_btn = QPushButton("Assign Role")
        self._assign_btn.setEnabled(False)
        self._assign_btn.clicked.connect(self._on_assign_clicked)
        approved_action_bar.addWidget(self._assign_btn)

        self._delete_btn = QPushButton("Delete Account")
        self._delete_btn.setEnabled(False)
        self._delete_btn.clicked.connect(self._on_delete_clicked)
        approved_action_bar.addWidget(self._delete_btn)

        self._issue_temp_password_btn = QPushButton("Issue Temporary Password")
        self._issue_temp_password_btn.setEnabled(False)
        self._issue_temp_password_btn.clicked.connect(self._on_issue_temp_password_clicked)
        approved_action_bar.addWidget(self._issue_temp_password_btn)

        approved_action_bar.addStretch(1)
        root.addLayout(approved_action_bar)

        self._approved_table = self._create_user_table()
        root.addWidget(self._approved_table)

    def _create_user_table(self) -> QTableWidget:
        table = QTableWidget(0, 11)
        table.setHorizontalHeaderLabels(
            [
                "Username",
                "Name",
                "Business Email",
                "Personal Email",
                "Phone",
                "Office",
                "Current Role",
                "Reset Status",
                "Reset Requested",
                "Employment",
                "Account",
            ]
        )
        table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        table.itemSelectionChanged.connect(lambda table=table: self._on_table_selection_changed(table))
        return table

    def load_users(self, rows: list[ManagedUserRow]) -> None:
        pending_rows = [row for row in rows if row.needs_approval]
        approved_rows = [row for row in rows if row.is_approved]

        self._load_table(self._pending_table, pending_rows, self._pending_account_ids)
        self._load_table(self._approved_table, approved_rows, self._approved_account_ids)

        self._pending_label.setText(f"Need Approval ({len(pending_rows)})")
        self._approved_label.setText(f"Approved Accounts ({len(approved_rows)})")
        count = len(rows)
        self._count_label.setText(
            f"{count} user{'s' if count != 1 else ''} total"
        )
        self._active_table = None
        self._on_selection_changed()

    def _load_table(
        self,
        table: QTableWidget,
        rows: list[ManagedUserRow],
        account_ids: list[int],
    ) -> None:
        account_ids.clear()
        table.clearSelection()
        table.setCurrentCell(-1, -1)
        table.setRowCount(len(rows))
        for row_index, row in enumerate(rows):
            account_ids.append(row.account_id)
            values = [
                row.username,
                row.full_name,
                row.business_email_label,
                row.personal_email_label,
                row.phone or "—",
                row.office_label,
                row.role_name or (row.role_code or "—"),
                row.password_reset_status_label,
                row.password_reset_requested_at_label,
                row.employment_status,
                row.account_status,
            ]
            for col_index, value in enumerate(values):
                item = QTableWidgetItem(value)
                item.setTextAlignment(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft)
                table.setItem(row_index, col_index, item)

    def selected_account_id(self) -> int | None:
        if self._active_table is None:
            return None
        row = self._active_table.currentRow()
        account_ids = self._account_ids_for_table(self._active_table)
        if row < 0 or row >= len(account_ids):
            return None
        return account_ids[row]

    def set_edit_office_enabled(self, enabled: bool) -> None:
        self._edit_office_btn.setEnabled(enabled)

    def _on_selection_changed(self) -> None:
        selected = self.selected_account_id() is not None
        self._edit_btn.setEnabled(selected)
        self._assign_btn.setEnabled(selected)
        self._delete_btn.setEnabled(selected)
        self._approve_btn.setEnabled(
            selected
            and self._active_table is self._pending_table
            and self._selected_account_status() != "ACTIVE"
        )
        self._issue_temp_password_btn.setEnabled(selected and self._selected_reset_status() == "PENDING")

    def _on_table_selection_changed(self, table: QTableWidget) -> None:
        if table.selectedItems():
            other_table = self._approved_table if table is self._pending_table else self._pending_table
            other_table.blockSignals(True)
            other_table.clearSelection()
            other_table.setCurrentCell(-1, -1)
            other_table.blockSignals(False)
            self._active_table = table
        elif self._active_table is table:
            self._active_table = None
            if self._pending_table.selectedItems():
                self._active_table = self._pending_table
            elif self._approved_table.selectedItems():
                self._active_table = self._approved_table
        self._on_selection_changed()

    def _on_edit_clicked(self) -> None:
        account_id = self.selected_account_id()
        if account_id is not None:
            self.edit_requested.emit(account_id)

    def _on_assign_clicked(self) -> None:
        account_id = self.selected_account_id()
        if account_id is not None:
            self.assign_role_requested.emit(account_id)

    def _on_delete_clicked(self) -> None:
        account_id = self.selected_account_id()
        if account_id is not None:
            self.delete_requested.emit(account_id)

    def _on_approve_clicked(self) -> None:
        account_id = self.selected_account_id()
        if account_id is not None:
            self.approve_requested.emit(account_id)

    def _on_issue_temp_password_clicked(self) -> None:
        account_id = self.selected_account_id()
        if account_id is not None:
            self.issue_temporary_password_requested.emit(account_id)

    def _selected_account_status(self) -> str | None:
        if self._active_table is None:
            return None
        row = self._active_table.currentRow()
        if row < 0:
            return None
        item = self._active_table.item(row, 10)
        if item is None:
            return None
        return item.text().strip().upper()

    def _selected_reset_status(self) -> str | None:
        if self._active_table is None:
            return None
        row = self._active_table.currentRow()
        if row < 0:
            return None
        item = self._active_table.item(row, 7)
        if item is None:
            return None
        return item.text().strip().upper()

    def _account_ids_for_table(self, table: QTableWidget) -> list[int]:
        if table is self._pending_table:
            return self._pending_account_ids
        return self._approved_account_ids


class UserProfileEditDialog(QDialog):
    def __init__(
        self,
        user: ManagedUserRow,
        offices: list[OfficeOptionRow],
        parent=None,
    ) -> None:
        super().__init__(parent)
        self._user = user
        self._offices = offices
        self.setWindowTitle(f"Edit Profile - {user.username}")
        self.setModal(True)
        self.setMinimumWidth(460)
        self._build_ui()

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        form = QFormLayout()
        form.setSpacing(10)

        self._first_name_input = QLineEdit(self._user.first_name)
        form.addRow("First Name *", self._first_name_input)

        self._last_name_input = QLineEdit(self._user.last_name)
        form.addRow("Last Name *", self._last_name_input)

        business_email_label = QLabel(self._user.business_email_label)
        business_email_label.setWordWrap(True)
        form.addRow("Business Email", business_email_label)

        self._personal_email_input = QLineEdit(self._user.personal_email or "")
        self._personal_email_input.setPlaceholderText("Optional personal email")
        form.addRow("Personal Email", self._personal_email_input)

        self._phone_input = QLineEdit(self._user.phone or "")
        form.addRow("Phone", self._phone_input)

        self._employment_combo = QComboBox()
        for value in ["ACTIVE", "SUSPENDED", "LEFT"]:
            self._employment_combo.addItem(value, value)
        self._employment_combo.setCurrentText(self._user.employment_status)
        form.addRow("Employment Status", self._employment_combo)

        self._office_combo = QComboBox()
        for office in self._offices:
            self._office_combo.addItem(office.label, office.id)
        for index in range(self._office_combo.count()):
            if int(self._office_combo.itemData(index)) == int(self._user.office_id):
                self._office_combo.setCurrentIndex(index)
                break
        form.addRow("Office", self._office_combo)

        root.addLayout(form)
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self._on_accept)
        buttons.rejected.connect(self.reject)
        root.addWidget(buttons)

    def _on_accept(self) -> None:
        if not self._first_name_input.text().strip():
            self._first_name_input.setFocus()
            return
        if not self._last_name_input.text().strip():
            self._last_name_input.setFocus()
            return
        self.accept()

    def get_data(self) -> UserProfileUpdateData:
        return UserProfileUpdateData(
            account_id=self._user.account_id,
            first_name=self._first_name_input.text().strip(),
            last_name=self._last_name_input.text().strip(),
            personal_email=self._personal_email_input.text().strip() or None,
            phone=self._phone_input.text().strip() or None,
            employment_status=str(self._employment_combo.currentData()),
            office_id=int(self._office_combo.currentData()),
        )


class OfficeCreateDialog(QDialog):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Add Office")
        self.setModal(True)
        self.setMinimumWidth(460)
        self._build_ui()

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        form = QFormLayout()
        form.setSpacing(10)

        self._office_name_input = QLineEdit()
        form.addRow("Office Name *", self._office_name_input)

        self._city_name_input = QLineEdit()
        form.addRow("City *", self._city_name_input)

        self._line1_input = QLineEdit()
        self._line1_input.setPlaceholderText("Optional")
        form.addRow("Address Line 1", self._line1_input)

        self._postcode_input = QLineEdit()
        self._postcode_input.setPlaceholderText("Optional")
        form.addRow("Postcode", self._postcode_input)

        self._phone_input = QLineEdit()
        self._phone_input.setPlaceholderText("Optional")
        form.addRow("Phone", self._phone_input)

        self._email_input = QLineEdit()
        self._email_input.setPlaceholderText("Optional")
        form.addRow("Email", self._email_input)

        root.addLayout(form)
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self._on_accept)
        buttons.rejected.connect(self.reject)
        root.addWidget(buttons)

    def _on_accept(self) -> None:
        if not self._office_name_input.text().strip():
            self._office_name_input.setFocus()
            return
        if not self._city_name_input.text().strip():
            self._city_name_input.setFocus()
            return
        self.accept()

    def get_data(self) -> OfficeCreateData:
        return OfficeCreateData(
            office_name=self._office_name_input.text().strip(),
            city_name=self._city_name_input.text().strip(),
            line1=self._line1_input.text().strip() or None,
            postcode=self._postcode_input.text().strip() or None,
            phone=self._phone_input.text().strip() or None,
            email=self._email_input.text().strip() or None,
        )


class OfficeEditDialog(QDialog):
    def __init__(self, offices: list[OfficeDetailRow], parent=None) -> None:
        super().__init__(parent)
        self._offices = offices
        self.setWindowTitle("Edit Office")
        self.setModal(True)
        self.setMinimumWidth(520)
        self._build_ui()
        self._load_office(0)

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        form = QFormLayout()
        form.setSpacing(10)

        self._office_selector = QComboBox()
        for office in self._offices:
            self._office_selector.addItem(office.label, office.id)
        self._office_selector.currentIndexChanged.connect(self._load_office)
        form.addRow("Office", self._office_selector)

        self._office_name_input = QLineEdit()
        form.addRow("Office Name *", self._office_name_input)

        self._city_name_input = QLineEdit()
        form.addRow("City *", self._city_name_input)

        self._line1_input = QLineEdit()
        form.addRow("Address Line 1 *", self._line1_input)

        self._postcode_input = QLineEdit()
        form.addRow("Postcode *", self._postcode_input)

        self._phone_input = QLineEdit()
        self._phone_input.setPlaceholderText("Optional")
        form.addRow("Phone", self._phone_input)

        self._email_input = QLineEdit()
        self._email_input.setPlaceholderText("Optional")
        form.addRow("Email", self._email_input)

        self._is_active_checkbox = QCheckBox("Office is active")
        form.addRow("", self._is_active_checkbox)

        root.addLayout(form)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self._on_accept)
        buttons.rejected.connect(self.reject)
        root.addWidget(buttons)

    def _load_office(self, index: int) -> None:
        if index < 0 or index >= len(self._offices):
            return
        office = self._offices[index]
        self._office_name_input.setText(office.office_name)
        self._city_name_input.setText(office.city_name)
        self._line1_input.setText(office.line1)
        self._postcode_input.setText(office.postcode)
        self._phone_input.setText(office.phone or "")
        self._email_input.setText(office.email or "")
        self._is_active_checkbox.setChecked(office.is_active)

    def _on_accept(self) -> None:
        if not self._office_name_input.text().strip():
            self._office_name_input.setFocus()
            return
        if not self._city_name_input.text().strip():
            self._city_name_input.setFocus()
            return
        if not self._line1_input.text().strip():
            self._line1_input.setFocus()
            return
        if not self._postcode_input.text().strip():
            self._postcode_input.setFocus()
            return
        self.accept()

    def get_data(self) -> OfficeUpdateData:
        return OfficeUpdateData(
            office_id=int(self._office_selector.currentData()),
            office_name=self._office_name_input.text().strip(),
            city_name=self._city_name_input.text().strip(),
            line1=self._line1_input.text().strip(),
            postcode=self._postcode_input.text().strip(),
            phone=self._phone_input.text().strip() or None,
            email=self._email_input.text().strip() or None,
            is_active=self._is_active_checkbox.isChecked(),
        )
