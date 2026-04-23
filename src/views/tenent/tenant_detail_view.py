from __future__ import annotations

from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QGroupBox,
    QLabel,
    QVBoxLayout,
)

from src.presenters.tenant_presenter import format_date
from src.presenters.tenant_presenter import format_optional
from src.presenters.tenant_presenter import format_tenant_status
from src.services.tenant_service import TenantData


class TenantDetailView(QDialog):
    def __init__(self, tenant: TenantData, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle(f"Tenant - {tenant.full_name}")
        self.setMinimumWidth(430)
        self._build_ui(tenant)

    def _build_ui(self, tenant: TenantData) -> None:
        layout = QVBoxLayout(self)

        details_box = QGroupBox("Tenant Details")
        form = QFormLayout(details_box)
        form.setSpacing(8)

        def row(label: str, value: str) -> None:
            form.addRow(QLabel(f"<b>{label}</b>"), QLabel(value))

        row("Name", tenant.full_name)
        row("Email", tenant.email)
        row("Phone", format_optional(tenant.phone))
        row("Occupation", format_optional(tenant.occupation))
        row("Date of Birth", format_date(tenant.dob))
        row("Status", format_tenant_status(tenant.status))
        row("Created By", format_optional(tenant.created_by_label))
        row("Created At", format_date(tenant.created_at))

        layout.addWidget(details_box)

        stats_box = QGroupBox("Tenant Activity")
        stats_form = QFormLayout(stats_box)
        stats_form.setSpacing(8)
        stats_form.addRow(QLabel("<b>Total Leases</b>"), QLabel(str(tenant.lease_count)))
        stats_form.addRow(QLabel("<b>Active Leases</b>"), QLabel(str(tenant.active_lease_count)))
        stats_form.addRow(QLabel("<b>Complaints</b>"), QLabel(str(tenant.complaint_count)))
        stats_form.addRow(QLabel("<b>Recorded Payments</b>"), QLabel(str(tenant.payment_count)))
        layout.addWidget(stats_box)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
