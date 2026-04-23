"""Author: Quang - 25037726"""

from __future__ import annotations

from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QGroupBox,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QVBoxLayout,
)

from src.core.enums import ApartmentStatus, ApartmentType
from src.services.apartment_service import ApartmentData

_APARTMENT_TYPE_LABELS: dict[str, str] = {
    "APARTMENT": "Apartment",
    "FLAT_SHARED": "Flat Shared",
    "FLAT": "Flat",
    "STUDIO": "Studio",
}


class ApartmentDetailView(QDialog):
    """Read-only display of a single apartment's details."""

    def __init__(self, apartment: ApartmentData, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle(f"Apartment — {apartment.unit_number}")
        self.setMinimumWidth(430)
        self._build_ui(apartment)

    def _build_ui(self, data: ApartmentData) -> None:
        layout = QVBoxLayout(self)
        details_box = QGroupBox("Apartment Details")
        form = QFormLayout(details_box)
        form.setSpacing(8)

        def row(label: str, value: str) -> None:
            form.addRow(QLabel(f"<b>{label}</b>"), QLabel(value))

        row("Unit Number", data.unit_number)
        row("Building", data.building_name)
        row("Address", data.address_line or "—")
        row("City", data.city_name or "—")
        row("Type", _type_label(data.apartment_type))
        row("Bedrooms", str(data.bedrooms))
        row("Bathrooms", str(data.bathrooms))
        row("Floor", str(data.floor) if data.floor is not None else "—")
        row("Max Tenants", str(data.max_tenants))
        row("Occupied Spaces", str(data.active_tenants))
        row("Available Spaces", str(data.available_tenants))
        row("Furnishing Type", data.furnishing_type or "—")
        row("Parking Type", data.parking_type or "—")
        row("Council Tax Band", data.council_tax_band or "—")
        row("Floor Area", f"{data.square_feet:,} sq ft")
        row("Monthly Rent", f"£{data.monthly_rent:,.2f}")
        row("Status", _status_label(data.status))
        row("Description", data.description or "—")

        layout.addWidget(details_box)

        occupancy_box = QGroupBox("Current Occupants")
        occupancy_layout = QVBoxLayout(occupancy_box)
        occupants_list = QListWidget()
        occupants_list.setMinimumHeight(90)
        occupants = data.occupant_labels or ["No active occupants"]
        for occupant in occupants:
            QListWidgetItem(occupant, occupants_list)
        occupancy_layout.addWidget(occupants_list)
        layout.addWidget(occupancy_box)

        maintenance_box = QGroupBox("Maintenance Summary")
        maintenance_form = QFormLayout(maintenance_box)
        maintenance_form.setSpacing(8)
        maintenance_form.addRow(
            QLabel("<b>Total Requests</b>"),
            QLabel(str(data.total_maintenance_requests)),
        )
        maintenance_form.addRow(
            QLabel("<b>Open Requests</b>"),
            QLabel(str(data.open_maintenance_requests)),
        )
        layout.addWidget(maintenance_box)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)


def _type_label(value: str) -> str:
    if value in _APARTMENT_TYPE_LABELS:
        return _APARTMENT_TYPE_LABELS[value]
    try:
        return ApartmentType(value).label
    except ValueError:
        return value or "—"


def _status_label(value: str) -> str:
    try:
        return ApartmentStatus(value).label
    except ValueError:
        return value or "—"
