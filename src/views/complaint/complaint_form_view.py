"""Complaint submission form dialog.
Author: Aceline - 24019399
"""
from __future__ import annotations

from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QLineEdit,
    QMessageBox,
    QSpinBox,
    QTextEdit,
    QVBoxLayout,
)


class ComplaintFormView(QDialog):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Submit Complaint")
        self.setMinimumWidth(420)
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        form = QFormLayout()
        form.setSpacing(10)

        self._tenant_id_input = QSpinBox()
        self._tenant_id_input.setRange(1, 999999)
        form.addRow("Tenant ID *", self._tenant_id_input)

        self._apartment_id_input = QSpinBox()
        self._apartment_id_input.setRange(0, 999999)
        self._apartment_id_input.setSpecialValueText("— None —")
        self._apartment_id_input.setValue(0)
        form.addRow("Apartment ID", self._apartment_id_input)

        self._description_input = QTextEdit()
        self._description_input.setPlaceholderText("Describe the complaint...")
        self._description_input.setMaximumHeight(120)
        form.addRow("Description *", self._description_input)

        layout.addLayout(form)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self._on_accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _on_accept(self) -> None:
        if not self._description_input.toPlainText().strip():
            QMessageBox.warning(self, "Validation", "Description is required.")
            return
        self.accept()

    def get_data(self) -> dict:
        apt_id = self._apartment_id_input.value()
        return {
            "tenant_id": self._tenant_id_input.value(),
            "apartment_id": apt_id if apt_id > 0 else None,
            "description": self._description_input.toPlainText().strip(),
        }