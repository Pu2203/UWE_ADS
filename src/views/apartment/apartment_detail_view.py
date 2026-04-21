from __future__ import annotations

from decimal import Decimal

from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QLabel,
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

    def __init__(self, apartment: ApartmentData, city_name: str, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle(f"Apartment — {apartment.unit_number}")
        self.setMinimumWidth(380)
        self._build_ui(apartment, city_name)

    def _build_ui(self, data: ApartmentData, city_name: str) -> None:
        layout = QVBoxLayout(self)
        form = QFormLayout()
        form.setSpacing(8)

        def row(label: str, value: str) -> None:
            form.addRow(QLabel(f"<b>{label}</b>"), QLabel(value))

        row("Unit Number", data.unit_number)
        row("Building", data.building_name)
        row("Address", data.address_line or "—")
        row("City", city_name)
        row("Type", _type_label(data.apartment_type))
        row("Bedrooms", str(data.bedrooms))
        row("Bathrooms", str(data.bathrooms))
        row("Floor", str(data.floor) if data.floor is not None else "—")
        row("Max Tenants", str(data.max_tenants))
        row("Furnishing Type", data.furnishing_type or "—")
        row("Parking Type", data.parking_type or "—")
        row("Council Tax Band", data.council_tax_band or "—")
        row("Floor Area", f"{data.square_feet:,} sq ft")
        row("Monthly Rent", f"£{data.monthly_rent:,.2f}")
        row("Status", _status_label(data.status))
        row("Description", data.description or "—")

        layout.addLayout(form)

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
