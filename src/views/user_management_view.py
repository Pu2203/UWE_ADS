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
    approve_requested = Signal(int)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._account_ids: list[int] = []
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

        self._edit_btn = QPushButton("Edit Profile")
        self._edit_btn.setEnabled(False)
        self._edit_btn.clicked.connect(self._on_edit_clicked)
        action_bar.addWidget(self._edit_btn)

        self._assign_btn = QPushButton("Assign Role")
        self._assign_btn.setEnabled(False)
        self._assign_btn.clicked.connect(self._on_assign_clicked)
        action_bar.addWidget(self._assign_btn)

        self._approve_btn = QPushButton("Approve Account")
        self._approve_btn.setEnabled(False)
        self._approve_btn.clicked.connect(self._on_approve_clicked)
        action_bar.addWidget(self._approve_btn)

        action_bar.addStretch(1)
        self._count_label = QLabel("")
        action_bar.addWidget(self._count_label)
        root.addLayout(action_bar)

        self._table = QTableWidget(0, 8)
        self._table.setHorizontalHeaderLabels(
            [
                "Username",
                "Name",
                "Email",
                "Phone",
                "Office",
                "Current Role",
                "Employment",
                "Account",
            ]
        )
        self._table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self._table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self._table.itemSelectionChanged.connect(self._on_selection_changed)
        root.addWidget(self._table)

    def load_users(self, rows: list[ManagedUserRow]) -> None:
        self._account_ids = []
        self._table.setRowCount(len(rows))
        for row_index, row in enumerate(rows):
            self._account_ids.append(row.account_id)
            values = [
                row.username,
                row.full_name,
                row.email,
                row.phone or "—",
                row.office_label,
                row.role_name or (row.role_code or "—"),
                row.employment_status,
                row.account_status,
            ]
            for col_index, value in enumerate(values):
                item = QTableWidgetItem(value)
                item.setTextAlignment(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft)
                self._table.setItem(row_index, col_index, item)

        count = len(rows)
        self._count_label.setText(f"{count} user{'s' if count != 1 else ''}")
        self._on_selection_changed()

    def selected_account_id(self) -> int | None:
        row = self._table.currentRow()
        if row < 0 or row >= len(self._account_ids):
            return None
        return self._account_ids[row]

    def set_edit_office_enabled(self, enabled: bool) -> None:
        self._edit_office_btn.setEnabled(enabled)

    def _on_selection_changed(self) -> None:
        selected = self.selected_account_id() is not None
        self._edit_btn.setEnabled(selected)
        self._assign_btn.setEnabled(selected)
        self._approve_btn.setEnabled(selected and self._selected_account_status() != "ACTIVE")

    def _on_edit_clicked(self) -> None:
        account_id = self.selected_account_id()
        if account_id is not None:
            self.edit_requested.emit(account_id)

    def _on_assign_clicked(self) -> None:
        account_id = self.selected_account_id()
        if account_id is not None:
            self.assign_role_requested.emit(account_id)

    def _on_approve_clicked(self) -> None:
        account_id = self.selected_account_id()
        if account_id is not None:
            self.approve_requested.emit(account_id)

    def _selected_account_status(self) -> str | None:
        row = self._table.currentRow()
        if row < 0:
            return None
        item = self._table.item(row, 7)
        if item is None:
            return None
        return item.text().strip().upper()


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

        self._email_input = QLineEdit(self._user.email)
        form.addRow("Email *", self._email_input)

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
        if not self._email_input.text().strip():
            self._email_input.setFocus()
            return
        self.accept()

    def get_data(self) -> UserProfileUpdateData:
        return UserProfileUpdateData(
            account_id=self._user.account_id,
            first_name=self._first_name_input.text().strip(),
            last_name=self._last_name_input.text().strip(),
            email=self._email_input.text().strip(),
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
