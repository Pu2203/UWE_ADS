"""Author: Quang - 25037726"""

from __future__ import annotations

from decimal import Decimal

from PySide6.QtWidgets import (
    QCheckBox,
    QHBoxLayout,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFormLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QInputDialog,
    QSpinBox,
    QVBoxLayout,
)

from src.core.enums import ApartmentStatus
from src.services.apartment_service import ApartmentData

_APARTMENT_TYPE_OPTIONS: list[tuple[str, str]] = [
    ("Apartment", "APARTMENT"),
    ("Flat Shared", "FLAT_SHARED"),
    ("Flat", "FLAT"),
    ("Studio", "STUDIO"),
]


class ApartmentFormView(QDialog):
    def __init__(
        self,
        cities: list[tuple[int, str]],
        apartment: ApartmentData | None = None,
        allow_global_settings: bool = False,
        on_add_city=None,
        on_add_type=None,
        on_add_status=None,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self._cities = cities
        self._apartment = apartment
        self._allow_global_settings = allow_global_settings
        self._on_add_city_cb = on_add_city
        self._on_add_type_cb = on_add_type
        self._on_add_status_cb = on_add_status
        self.setWindowTitle("Edit Apartment" if apartment else "Add Apartment")
        self.setMinimumWidth(420)
        self._build_ui()
        if apartment:
            self._populate(apartment)

    # ------------------------------------------------------------------ #
    # Build                                                                #
    # ------------------------------------------------------------------ #

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)

        form = QFormLayout()
        form.setSpacing(10)

        self._unit_input = QLineEdit()
        self._unit_input.setPlaceholderText("e.g. A-101")
        form.addRow("Unit Number", self._unit_input)

        self._building_input = QLineEdit()
        self._building_input.setPlaceholderText("e.g. Riverside Block")
        form.addRow("Building Name", self._building_input)

        self._address_input = QLineEdit()
        self._address_input.setPlaceholderText("e.g. 12 Station Road")
        form.addRow("Address *", self._address_input)

        self._city_combo = QComboBox()
        for city_id, city_name in self._cities:
            self._city_combo.addItem(city_name, userData=city_id)
        city_row = QHBoxLayout()
        city_row.addWidget(self._city_combo)
        if self._allow_global_settings:
            self._add_city_btn = QPushButton("+ Add")
            self._add_city_btn.clicked.connect(self._on_add_city)
            city_row.addWidget(self._add_city_btn)
        form.addRow("City *", city_row)

        self._type_combo = QComboBox()
        for label, code in _APARTMENT_TYPE_OPTIONS:
            self._type_combo.addItem(label, userData=code)
        type_row = QHBoxLayout()
        type_row.addWidget(self._type_combo)
        if self._allow_global_settings:
            self._add_type_btn = QPushButton("+ Add")
            self._add_type_btn.clicked.connect(self._on_add_type)
            type_row.addWidget(self._add_type_btn)
        form.addRow("Type *", type_row)

        self._student_only_checkbox = QCheckBox("Student only")
        form.addRow("Tenancy", self._student_only_checkbox)

        self._bedrooms_spin = QSpinBox()
        self._bedrooms_spin.setRange(0, 10)
        self._bedrooms_spin.setValue(1)
        form.addRow("Bedrooms", self._bedrooms_spin)

        self._bathrooms_spin = QSpinBox()
        self._bathrooms_spin.setRange(1, 10)
        self._bathrooms_spin.setValue(1)
        form.addRow("Bathrooms", self._bathrooms_spin)

        self._floor_spin = QSpinBox()
        self._floor_spin.setRange(-5, 120)
        self._floor_spin.setValue(0)
        form.addRow("Floor", self._floor_spin)

        self._max_tenants_spin = QSpinBox()
        self._max_tenants_spin.setRange(1, 20)
        self._max_tenants_spin.setValue(1)
        form.addRow("Max Tenants", self._max_tenants_spin)

        self._furnishing_input = QLineEdit()
        self._furnishing_input.setPlaceholderText("e.g. Furnished")
        form.addRow("Furnishing Type", self._furnishing_input)

        self._parking_input = QLineEdit()
        self._parking_input.setPlaceholderText("e.g. Allocated")
        form.addRow("Parking Type", self._parking_input)

        self._council_tax_input = QLineEdit()
        self._council_tax_input.setPlaceholderText("e.g. C")
        form.addRow("Council Tax Band", self._council_tax_input)

        self._description_input = QLineEdit()
        self._description_input.setPlaceholderText("Short description")
        form.addRow("Description", self._description_input)

        self._sqft_spin = QSpinBox()
        self._sqft_spin.setRange(100, 99999)
        self._sqft_spin.setSuffix(" sq ft")
        self._sqft_spin.setValue(600)
        form.addRow("Floor Area", self._sqft_spin)

        self._rent_spin = QDoubleSpinBox()
        self._rent_spin.setRange(0, 99999.99)
        self._rent_spin.setDecimals(2)
        self._rent_spin.setPrefix("£ ")
        self._rent_spin.setValue(800.00)
        form.addRow("Monthly Rent *", self._rent_spin)

        self._status_combo = QComboBox()
        for apt_status in ApartmentStatus:
            self._status_combo.addItem(apt_status.label, userData=apt_status.value)
        status_row = QHBoxLayout()
        status_row.addWidget(self._status_combo)
        if self._allow_global_settings:
            self._add_status_btn = QPushButton("+ Add")
            self._add_status_btn.clicked.connect(self._on_add_status)
            status_row.addWidget(self._add_status_btn)
        form.addRow("Status *", status_row)

        layout.addLayout(form)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self._on_accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    # ------------------------------------------------------------------ #
    # Pre-fill for edit                                                    #
    # ------------------------------------------------------------------ #

    def _populate(self, data: ApartmentData) -> None:
        self._unit_input.setText(data.unit_number)
        self._building_input.setText(data.building_name)
        self._address_input.setText(data.address_line)

        for i in range(self._city_combo.count()):
            if self._city_combo.itemData(i) == data.city_id:
                self._city_combo.setCurrentIndex(i)
                break

        for i in range(self._type_combo.count()):
            if self._type_combo.itemData(i) == data.apartment_type:
                self._type_combo.setCurrentIndex(i)
                break

        self._bedrooms_spin.setValue(data.bedrooms)
        self._bathrooms_spin.setValue(data.bathrooms)
        self._floor_spin.setValue(data.floor or 0)
        self._max_tenants_spin.setValue(data.max_tenants)
        self._furnishing_input.setText(data.furnishing_type or "")
        self._parking_input.setText(data.parking_type or "")
        self._council_tax_input.setText(data.council_tax_band or "")
        self._description_input.setText(data.description or "")
        self._sqft_spin.setValue(data.square_feet)
        self._rent_spin.setValue(float(data.monthly_rent))
        self._student_only_checkbox.setChecked(data.is_student_only)

        for i in range(self._status_combo.count()):
            if self._status_combo.itemData(i) == data.status:
                self._status_combo.setCurrentIndex(i)
                break

    # ------------------------------------------------------------------ #
    # Validation + accept                                                  #
    # ------------------------------------------------------------------ #

    def _on_add_city(self) -> None:
        if self._on_add_city_cb is None:
            return
        city_name, ok = QInputDialog.getText(self, "Add City", "City name:")
        if not ok:
            return
        try:
            city_id, created_city = self._on_add_city_cb(city_name)
        except Exception as exc:
            QMessageBox.warning(self, "Add City", str(exc))
            return
        self._city_combo.addItem(created_city, userData=city_id)
        self._city_combo.setCurrentIndex(self._city_combo.count() - 1)

    def _on_add_type(self) -> None:
        if self._on_add_type_cb is None:
            return
        type_code, ok = QInputDialog.getText(self, "Add Apartment Type", "Type code (e.g. FOUR_BED):")
        if not ok:
            return
        try:
            _, created_type = self._on_add_type_cb(type_code)
        except Exception as exc:
            QMessageBox.warning(self, "Add Apartment Type", str(exc))
            return
        self._type_combo.addItem(created_type.replace("_", " ").title(), userData=created_type)
        self._type_combo.setCurrentIndex(self._type_combo.count() - 1)

    def _on_add_status(self) -> None:
        if self._on_add_status_cb is None:
            return
        status_code, ok = QInputDialog.getText(
            self,
            "Add Status",
            "Status code (AVAILABLE, OCCUPIED, MAINTENANCE, INACTIVE):",
        )
        if not ok:
            return
        try:
            created_status = self._on_add_status_cb(status_code)
        except Exception as exc:
            QMessageBox.warning(self, "Add Status", str(exc))
            return
        for i in range(self._status_combo.count()):
            if self._status_combo.itemData(i) == created_status:
                self._status_combo.setCurrentIndex(i)
                return
        self._status_combo.addItem(created_status.replace("_", " ").title(), userData=created_status)
        self._status_combo.setCurrentIndex(self._status_combo.count() - 1)

    def _on_accept(self) -> None:
        if not self._address_input.text().strip():
            QMessageBox.warning(self, "Validation", "Address is required.")
            return
        if self._city_combo.count() == 0:
            QMessageBox.warning(self, "Validation", "No cities available.")
            return
        self.accept()

    # ------------------------------------------------------------------ #
    # Read-back                                                            #
    # ------------------------------------------------------------------ #

    def get_data(self) -> ApartmentData:
        return ApartmentData(
            unit_number=self._unit_input.text().strip(),
            building_name=self._building_input.text().strip(),
            address_line=self._address_input.text().strip(),
            city_id=self._city_combo.currentData(),
            apartment_type=self._type_combo.currentData(),
            bedrooms=self._bedrooms_spin.value(),
            bathrooms=self._bathrooms_spin.value(),
            floor=self._floor_spin.value(),
            furnishing_type=self._furnishing_input.text().strip() or None,
            parking_type=self._parking_input.text().strip() or None,
            council_tax_band=self._council_tax_input.text().strip() or None,
            square_feet=self._sqft_spin.value(),
            max_tenants=self._max_tenants_spin.value(),
            monthly_rent=Decimal(str(self._rent_spin.value())),
            status=self._status_combo.currentData(),
            description=self._description_input.text().strip() or None,
            is_student_only=self._student_only_checkbox.isChecked(),
        )
