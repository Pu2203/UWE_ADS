"""Tenant detail view — read-only display of tenant info.
Author: <YOUR NAME> - <YOUR STUDENT ID>
"""
from __future__ import annotations

from PySide6.QtWidgets import (
    QDialog,
    QFormLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
)

from src.services.tenant_service import TenantRow


class TenantDetailView(QDialog):
    def __init__(self, tenant: TenantRow, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle(f"Tenant: {tenant.first_name} {tenant.last_name}")
        self.setMinimumWidth(400)
        self._build_ui(tenant)

    def _build_ui(self, tenant: TenantRow) -> None:
        layout = QVBoxLayout(self)

        form = QFormLayout()
        form.setSpacing(10)

        form.addRow("ID:", QLabel(str(tenant.id)))
        form.addRow("First Name:", QLabel(tenant.first_name))
        form.addRow("Last Name:", QLabel(tenant.last_name))
        form.addRow("Email:", QLabel(tenant.email))
        form.addRow("Phone:", QLabel(tenant.phone or "—"))
        form.addRow("Date of Birth:", QLabel(str(tenant.dob) if tenant.dob else "—"))
        form.addRow("Occupation:", QLabel(tenant.occupation or "—"))
        form.addRow("Status:", QLabel(tenant.status))

        layout.addLayout(form)

        close_btn = QPushButton("Close")
        close_btn.clicked.connect(self.accept)
        layout.addWidget(close_btn)