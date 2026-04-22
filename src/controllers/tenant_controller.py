"""Controller for tenant management screens.
Author: Aceline - 24019399
"""
from __future__ import annotations

from PySide6.QtWidgets import QDialog, QMessageBox

from src.core.exceptions import DuplicateError, NotFoundError, ValidationError
from src.core.session_state import SessionUser
from src.services.tenant_service import TenantService
from src.views.tenent.tenant_form_view import TenantFormView
from src.views.tenent.tenant_list_view import TenantListView


class TenantController:
    def __init__(self, user: SessionUser) -> None:
        self._user = user
        self._service = TenantService()
        self._view = TenantListView()
        self._connect_signals()
        self._refresh()

    def get_view(self) -> TenantListView:
        return self._view

    # ── Signal connections ──────────────────────────────

    def _connect_signals(self) -> None:
        self._view.add_requested.connect(self._on_add)
        self._view.edit_requested.connect(self._on_edit)
        self._view.delete_requested.connect(self._on_delete)
        self._view.search_changed.connect(self._on_search)

    # ── Refresh ─────────────────────────────────────────

    def _refresh(self) -> None:
        rows = self._service.list_tenants()
        self._view.load_data(rows)

    # ── Handlers ────────────────────────────────────────

    def _on_add(self) -> None:
        dialog = TenantFormView(parent=self._view)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            data = dialog.get_data()
            try:
                self._service.register_tenant(
                    created_by_employee_id=self._user.id,
                    **data,
                )
                self._refresh()
                QMessageBox.information(
                    self._view, "Success", "Tenant registered successfully."
                )
            except (ValidationError, DuplicateError) as exc:
                QMessageBox.warning(self._view, "Validation Error", str(exc))
            except Exception as exc:
                QMessageBox.critical(self._view, "Error", str(exc))

    def _on_edit(self, tenant_id: int) -> None:
        try:
            tenant_row = self._service.get_tenant(tenant_id)
        except NotFoundError as exc:
            QMessageBox.warning(self._view, "Not Found", str(exc))
            return

        dialog = TenantFormView(tenant=tenant_row, parent=self._view)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            data = dialog.get_data()
            try:
                self._service.update_contact_details(
                    tenant_id,
                    email=data.get("email"),
                    phone=data.get("phone"),
                    occupation=data.get("occupation"),
                )
                self._refresh()
                QMessageBox.information(
                    self._view, "Success", "Tenant updated successfully."
                )
            except (ValidationError, DuplicateError) as exc:
                QMessageBox.warning(self._view, "Validation Error", str(exc))
            except Exception as exc:
                QMessageBox.critical(self._view, "Error", str(exc))

    def _on_delete(self, tenant_id: int) -> None:
        confirm = QMessageBox.question(
            self._view,
            "Confirm Deactivate",
            "Are you sure you want to deactivate this tenant?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if confirm != QMessageBox.StandardButton.Yes:
            return
        try:
            self._service.deactivate_tenant(tenant_id)
            self._refresh()
        except NotFoundError as exc:
            QMessageBox.warning(self._view, "Not Found", str(exc))
        except Exception as exc:
            QMessageBox.critical(self._view, "Error", str(exc))

    def _on_search(self, search_text: str) -> None:
        if search_text.strip():
            try:
                rows = self._service.search_tenants(search_text)
            except ValidationError:
                rows = self._service.list_tenants()
        else:
            rows = self._service.list_tenants()
        self._view.load_data(rows)