from __future__ import annotations

from PySide6.QtWidgets import QDialog, QMessageBox

from src.core.exceptions import NotFoundError, OperationNotAllowedError
from src.core.session_state import SessionUser
from src.services.apartment_service import ApartmentService
from src.views.apartment.apartment_form_view import ApartmentFormView
from src.views.apartment.apartment_list_view import ApartmentListView


class ApartmentController:
    def __init__(self, user: SessionUser) -> None:
        self._user = user
        self._service = ApartmentService()
        self._view = ApartmentListView()
        self._connect_signals()
        self._refresh()

    # ------------------------------------------------------------------ #
    # Public                                                               #
    # ------------------------------------------------------------------ #

    def get_view(self) -> ApartmentListView:
        return self._view

    # ------------------------------------------------------------------ #
    # Internal                                                             #
    # ------------------------------------------------------------------ #

    def _connect_signals(self) -> None:
        self._view.add_requested.connect(self._on_add)
        self._view.edit_requested.connect(self._on_edit)
        self._view.delete_requested.connect(self._on_delete)
        self._view.filter_changed.connect(self._on_filter)

    def _refresh(
        self,
        city_id: int | None = None,
        apartment_type: str | None = None,
        status: str | None = None,
        search: str = "",
    ) -> None:
        cities = self._service.get_cities()
        self._view.set_cities(cities)
        rows = self._service.list_apartments(
            city_id=city_id,
            apartment_type=apartment_type,
            status=status,
            search=search or None,
        )
        self._view.load_data(rows)

    def _on_add(self) -> None:
        cities = self._service.get_cities()
        dialog = ApartmentFormView(cities=cities, parent=self._view)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            data = dialog.get_data()
            try:
                self._service.create_apartment(data)
                self._refresh()
            except Exception as exc:
                QMessageBox.critical(self._view, "Error", str(exc))

    def _on_edit(self, apartment_id: int) -> None:
        try:
            apartment = self._service.get_by_id(apartment_id)
        except NotFoundError as exc:
            QMessageBox.warning(self._view, "Not Found", str(exc))
            return
        cities = self._service.get_cities()
        dialog = ApartmentFormView(cities=cities, apartment=apartment, parent=self._view)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            data = dialog.get_data()
            try:
                self._service.update_apartment(apartment_id, data)
                self._refresh()
            except Exception as exc:
                QMessageBox.critical(self._view, "Error", str(exc))

    def _on_delete(self, apartment_id: int) -> None:
        confirm = QMessageBox.question(
            self._view,
            "Confirm Delete",
            "Are you sure you want to delete this apartment?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if confirm != QMessageBox.StandardButton.Yes:
            return
        try:
            self._service.delete_apartment(apartment_id)
            self._refresh()
        except (NotFoundError, OperationNotAllowedError) as exc:
            QMessageBox.warning(self._view, "Cannot Delete", str(exc))
        except Exception as exc:
            QMessageBox.critical(self._view, "Error", str(exc))

    def _on_filter(
        self,
        city_id: int | None,
        apartment_type: str | None,
        status: str | None,
        search: str,
    ) -> None:
        rows = self._service.list_apartments(
            city_id=city_id,
            apartment_type=apartment_type,
            status=status,
            search=search or None,
        )
        self._view.load_data(rows)
